// lib.rs
use anchor_lang::prelude::*;
use anchor_lang::system_program; // Required for CPI transfers
use anchor_spl::token::{TokenAccount};

pub mod state; // Make sure this line exists
pub mod error; // Make sure this line exists

use state::*; // Bring Bounty, BountyStatus, BountyStats into scope
use error::ErrorCode;

declare_id!("AKYLJUyyFNGR1M1v1YCUBPopnNpPaM8jjqEzVGLG1jbA"); // Your Program ID

#[program]
pub mod tra_bounty {
    use super::*;

    pub fn initialize_stats(ctx: Context<InitializeStats>) -> Result<()> {
        let stats = &mut ctx.accounts.bounty_stats;
        stats.total_bounties = 0;
        stats.total_volume = 0;
        stats.completed_bounties = 0;
        stats.bump = ctx.bumps.bounty_stats; // Corrected: Use ctx.bumps
        msg!("Bounty statistics initialized.");
        Ok(())
    }

    pub fn create_bounty(
        ctx: Context<CreateBounty>,
        tra_mint_passed_in: Pubkey,
        title: String,
        description: String,
        deliverables: String,
        tags: Vec<String>, // This param was in your spec
        upfront_percent: u8,
        amount: u64,
    ) -> Result<()> {
        // Validation
        require!(title.len() <= 60, ErrorCode::TitleTooLong);
        require!(description.len() <= 500, ErrorCode::DescriptionTooLong);
        require!(deliverables.len() <= 300, ErrorCode::DeliverablesTooLong);
        require!(tags.len() <= 5, ErrorCode::TagsTooLong); // Max 5 tags
        for tag in tags.iter() {
            require!(tag.len() <= 20, ErrorCode::TagTooLong); // Max 20 chars per tag
        }
        require!(upfront_percent <= 50, ErrorCode::UpfrontTooHigh);
        require!(amount > 0, ErrorCode::InvalidAmount);

        let tra_nft_token_account = &ctx.accounts.tra_nft_token_account;
        require!(
            tra_nft_token_account.owner == ctx.accounts.owner.key(),
            ErrorCode::TraNftVerificationFailed
        );
        require!(
            tra_nft_token_account.mint == tra_mint_passed_in,
            ErrorCode::TraNftVerificationFailed
        );
        require!(tra_nft_token_account.amount > 0, ErrorCode::TraNftVerificationFailed);

        let bounty_account_info = ctx.accounts.bounty.to_account_info(); // Get AccountInfo for CPI

        // Set fields on the mutable reference
        let bounty = &mut ctx.accounts.bounty;
        bounty.tra_mint = tra_mint_passed_in;
        bounty.owner = ctx.accounts.owner.key();
        bounty.worker = None;
        bounty.title = title;
        bounty.description = description;
        bounty.deliverables = deliverables;
        bounty.tags = tags; // Now this should work if state.rs is correct
        bounty.total_amount = amount;
        bounty.upfront_percent = upfront_percent;
        bounty.status = BountyStatus::Open;
        bounty.created_at = Clock::get()?.unix_timestamp;
        bounty.claimed_at = None;
        bounty.submitted_at = None;
        bounty.work_submission = String::new();
        bounty.bump = ctx.bumps.bounty; // Corrected: Use ctx.bumps

        // Transfer SOL to bounty PDA
        system_program::transfer(
            CpiContext::new(
                ctx.accounts.system_program.to_account_info(),
                system_program::Transfer {
                    from: ctx.accounts.owner.to_account_info(),
                    to: bounty_account_info, // Use the AccountInfo for CPI
                },
            ),
            amount,
        )?;

        let stats = &mut ctx.accounts.bounty_stats;
        stats.total_bounties = stats.total_bounties.checked_add(1).unwrap();
        stats.total_volume = stats.total_volume.checked_add(amount).unwrap();

        msg!("Bounty created for TRA: {}", tra_mint_passed_in);
        Ok(())
    }

    pub fn claim_bounty(ctx: Context<ClaimBounty>) -> Result<()> {
        let bounty_account_info = ctx.accounts.bounty.to_account_info(); // Get AccountInfo for CPI
        let bounty = &mut ctx.accounts.bounty; // Mutable borrow after getting AccountInfo

        require!(bounty.status == BountyStatus::Open, ErrorCode::BountyNotOpen);
        require!(bounty.worker.is_none(), ErrorCode::BountyAlreadyClaimed);

        bounty.worker = Some(ctx.accounts.worker.key());
        bounty.claimed_at = Some(Clock::get()?.unix_timestamp);
        bounty.status = BountyStatus::InProgress;

        let upfront_payment_amount = bounty
            .total_amount
            .checked_mul(bounty.upfront_percent as u64)
            .unwrap_or(0) // Default to 0 if multiplication fails (e.g. total_amount is huge)
            .checked_div(100)
            .unwrap_or(0); // Default to 0 if division fails (e.g. percent is 0)

        if upfront_payment_amount > 0 {
            let tra_mint_key = bounty.tra_mint.key();
            let owner_key = bounty.owner.key();
            let seeds = &[
                b"bounty".as_ref(),
                tra_mint_key.as_ref(),
                owner_key.as_ref(),
                &[bounty.bump], // Use the bump from the already loaded bounty account
            ];
            let signer_seeds = &[&seeds[..]];

            let transfer_instruction = anchor_lang::solana_program::system_instruction::transfer(
                &bounty_account_info.key(),
                &ctx.accounts.worker.key(),
                upfront_payment_amount,
            );

            anchor_lang::solana_program::program::invoke_signed(
                &transfer_instruction,
                &[
                    bounty_account_info.clone(), // From account (PDA)
                    ctx.accounts.worker.to_account_info(), // To account
                    ctx.accounts.system_program.to_account_info(), // System program for the transfer
                ],
                signer_seeds,
            )?;
        }
        msg!("Bounty {} claimed by {}", bounty.key(), ctx.accounts.worker.key());
        Ok(())
    }

    pub fn submit_work(ctx: Context<SubmitWork>, work_submission: String) -> Result<()> {
        let bounty = &mut ctx.accounts.bounty;

        require!(work_submission.len() <= 500, ErrorCode::WorkSubmissionTooLong);
        require!(
            bounty.worker.is_some() && bounty.worker.unwrap() == ctx.accounts.worker.key(),
            ErrorCode::NotBountyWorker
        );
        require!(bounty.status == BountyStatus::InProgress, ErrorCode::BountyNotInProgress);

        bounty.work_submission = work_submission;
        bounty.submitted_at = Some(Clock::get()?.unix_timestamp);
        bounty.status = BountyStatus::Submitted;

        msg!("Work submitted for bounty {} by {}", bounty.key(), ctx.accounts.worker.key());
        Ok(())
    }

    pub fn approve_work(ctx: Context<ApproveWork>) -> Result<()> {
        let bounty_account_info = ctx.accounts.bounty.to_account_info(); // Get AccountInfo for CPI
        let bounty = &mut ctx.accounts.bounty; // Mutable borrow after

        require!(bounty.owner == ctx.accounts.owner.key(), ErrorCode::NotBountyOwner);
        require!(bounty.status == BountyStatus::Submitted, ErrorCode::BountyNotSubmitted);
        require!(bounty.worker.is_some(), ErrorCode::NotBountyWorker); // Should be set

        let worker_dest_account_info = ctx.accounts.worker.to_account_info();

        let upfront_payment_amount = bounty
            .total_amount
            .checked_mul(bounty.upfront_percent as u64)
            .unwrap_or(0)
            .checked_div(100)
            .unwrap_or(0);
        
        let remaining_payment_amount = bounty.total_amount.checked_sub(upfront_payment_amount).unwrap_or(0);

        if remaining_payment_amount > 0 {
            let tra_mint_key = bounty.tra_mint.key();
            let owner_key = bounty.owner.key();
            let seeds = &[
                b"bounty".as_ref(),
                tra_mint_key.as_ref(),
                owner_key.as_ref(),
                &[bounty.bump],
            ];
            let signer_seeds = &[&seeds[..]];

            system_program::transfer(
                CpiContext::new_with_signer(
                    ctx.accounts.system_program.to_account_info(),
                    system_program::Transfer {
                        from: bounty_account_info, // Use AccountInfo for CPI
                        to: worker_dest_account_info,
                    },
                    signer_seeds,
                ),
                remaining_payment_amount,
            )?;
        }

        bounty.status = BountyStatus::Completed;

        let stats = &mut ctx.accounts.bounty_stats;
        stats.completed_bounties = stats.completed_bounties.checked_add(1).unwrap();

        msg!("Work approved for bounty {}. Fully paid to {}", bounty.key(), bounty.worker.unwrap());
        Ok(())
    }

    pub fn cancel_bounty(ctx: Context<CancelBounty>) -> Result<()> {
        let bounty_account_info = ctx.accounts.bounty.to_account_info(); // Get AccountInfo for CPI
        let bounty = &mut ctx.accounts.bounty; // Mutable borrow after

        require!(bounty.owner == ctx.accounts.owner_signer.key(), ErrorCode::NotBountyOwner);

        let amount_to_refund: u64;

        match bounty.status {
            BountyStatus::Open => {
                amount_to_refund = bounty.total_amount;
            }
            BountyStatus::InProgress => {
                let upfront_payment_amount = bounty
                    .total_amount
                    .checked_mul(bounty.upfront_percent as u64)
                    .unwrap_or(0)
                    .checked_div(100)
                    .unwrap_or(0);
                amount_to_refund = bounty.total_amount.checked_sub(upfront_payment_amount).unwrap_or(0);
            }
            _ => {
                return err!(ErrorCode::CannotCancelBountyInCurrentState);
            }
        }

        if amount_to_refund > 0 {
            let tra_mint_key = bounty.tra_mint.key();
            let owner_key = bounty.owner.key();
            let seeds = &[
                b"bounty".as_ref(),
                tra_mint_key.as_ref(),
                owner_key.as_ref(),
                &[bounty.bump],
            ];
            let signer_seeds = &[&seeds[..]];

            system_program::transfer(
                CpiContext::new_with_signer(
                    ctx.accounts.system_program.to_account_info(),
                    system_program::Transfer {
                        from: bounty_account_info, // Use AccountInfo for CPI
                        to: ctx.accounts.owner_account_for_refund.to_account_info(),
                    },
                    signer_seeds,
                ),
                amount_to_refund,
            )?;
        }

        bounty.status = BountyStatus::Cancelled;

        msg!("Bounty {} cancelled by owner. {} lamports refunded.", bounty.key(), amount_to_refund);
        Ok(())
    }
}

// --- Context Structs ---
// (Your context structs from before, ensure they align with these changes if needed)
// ... (InitializeStats, CreateBounty, ClaimBounty, SubmitWork, ApproveWork, CancelBounty)
// Make sure the MAX_SIZE constants in state.rs are accurate for your structs.
// The context structs you provided previously should largely still work with the borrow checker fixes.
// A key change is that when `bounty` is used in a CPI for transfer, you pass `bounty_account_info`
// (derived from `ctx.accounts.bounty.to_account_info()`) to the CPI context,
// while still using the `bounty` mutable reference to change its fields.

#[derive(Accounts)]
pub struct InitializeStats<'info> {
    #[account(
        init,
        payer = payer,
        space = 8 + BountyStats::MAX_SIZE,
        seeds = [b"bounty_stats"],
        bump
    )]
    pub bounty_stats: Account<'info, BountyStats>,
    #[account(mut)]
    pub payer: Signer<'info>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
#[instruction(tra_mint_passed_in: Pubkey, title: String, description: String, deliverables: String, tags: Vec<String>, upfront_percent: u8, amount: u64)] // Ensure all args used in seeds or needed for space are here
pub struct CreateBounty<'info> {
    #[account(
        init,
        payer = owner,
        space = 8 + Bounty::MAX_SIZE, // Make sure Bounty::MAX_SIZE is correct
        seeds = [b"bounty", tra_mint_passed_in.as_ref(), owner.key().as_ref()],
        bump
    )]
    pub bounty: Account<'info, Bounty>,

    #[account(mut)]
    pub owner: Signer<'info>,

    #[account(
        constraint = tra_nft_token_account.mint == tra_mint_passed_in @ ErrorCode::TraNftVerificationFailed,
        constraint = tra_nft_token_account.owner == owner.key() @ ErrorCode::TraNftVerificationFailed,
        constraint = tra_nft_token_account.amount > 0 @ ErrorCode::TraNftVerificationFailed
    )]
    pub tra_nft_token_account: Account<'info, TokenAccount>,

    #[account(
        mut,
        seeds = [b"bounty_stats"],
        bump = bounty_stats.bump, // Assumes bounty_stats is initialized and bump is known/stored
    )]
    pub bounty_stats: Account<'info, BountyStats>,

    pub system_program: Program<'info, System>,
}


#[derive(Accounts)]
pub struct ClaimBounty<'info> {
    #[account(
        mut,
        seeds = [b"bounty", bounty.tra_mint.as_ref(), bounty.owner.as_ref()],
        bump = bounty.bump
    )]
    pub bounty: Account<'info, Bounty>,

    #[account(mut)]
    pub worker: Signer<'info>,

    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
#[instruction(work_submission: String)] // If work_submission is used for space, add it
pub struct SubmitWork<'info> {
    #[account(
        mut,
        seeds = [b"bounty", bounty.tra_mint.as_ref(), bounty.owner.as_ref()],
        bump = bounty.bump,
        constraint = bounty.worker.is_some() && bounty.worker.unwrap() == worker.key() @ ErrorCode::NotBountyWorker
    )]
    pub bounty: Account<'info, Bounty>,

    pub worker: Signer<'info>,
}

#[derive(Accounts)]
pub struct ApproveWork<'info> {
    #[account(
        mut,
        seeds = [b"bounty", bounty.tra_mint.as_ref(), bounty.owner.as_ref()],
        bump = bounty.bump,
        constraint = bounty.owner == owner.key() @ ErrorCode::NotBountyOwner
    )]
    pub bounty: Account<'info, Bounty>,

    #[account(mut)]
    pub owner: Signer<'info>,

    /// CHECK: This account is the recipient of the bounty payment.
    /// Its address is constrained by `bounty.worker`, which is set when a worker
    /// claims the bounty and is verified against the signer in `claim_bounty`
    /// and `submit_work`. The `bounty` account itself is protected by seeds.
    #[account(mut, address = bounty.worker.unwrap() @ ErrorCode::NotBountyWorker)]
    pub worker: AccountInfo<'info>, // Changed to AccountInfo, address constraint checks it

    #[account(
        mut,
        seeds = [b"bounty_stats"],
        bump = bounty_stats.bump,
    )]
    pub bounty_stats: Account<'info, BountyStats>,

    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct CancelBounty<'info> {
    #[account(
        mut,
        seeds = [b"bounty", bounty.tra_mint.as_ref(), bounty.owner.as_ref()],
        bump = bounty.bump,
        constraint = bounty.owner == owner_signer.key() @ ErrorCode::NotBountyOwner
    )]
    pub bounty: Account<'info, Bounty>,

    pub owner_signer: Signer<'info>, // The signer must be the original owner

    /// CHECK: This account is the recipient of the bounty refund.
    /// Its address is constrained to be `bounty.owner`, ensuring the refund
    /// goes to the original creator of the bounty.
    #[account(mut, address = bounty.owner @ ErrorCode::NotBountyOwner)] // Refund goes to original owner
    pub owner_account_for_refund: AccountInfo<'info>,

    pub system_program: Program<'info, System>,
}
// state.rs
use anchor_lang::prelude::*;

#[account]
pub struct Bounty {
    pub tra_mint: Pubkey,           // 32
    pub owner: Pubkey,              // 32
    pub worker: Option<Pubkey>,     // 33 (1 + 32)
    pub title: String,              // 4 + 60 = 64
    pub description: String,        // 4 + 500 = 504
    pub deliverables: String,       // 4 + 300 = 304
    pub tags: Vec<String>,          // 4 + (5 * (4 + 20)) = 4 + 120 = 124 (approx, needs careful sizing)
    pub total_amount: u64,          // 8
    pub upfront_percent: u8,        // 1
    pub status: BountyStatus,       // 1 (enum discriminator)
    pub created_at: i64,            // 8
    pub claimed_at: Option<i64>,    // 9 (1 + 8)
    pub submitted_at: Option<i64>,  // 9
    pub work_submission: String,    // 4 + 500 = 504
    pub bump: u8,                   // 1
}

impl Bounty {
    // Calculate MAX_SIZE carefully.
    // For Vec<String>, it's tricky. Max 5 tags, each max 20 chars.
    // Size of Vec = 4 (for length)
    // Size of each String = 4 (for length) + characters
    // Max tags size = 4 (vec len) + 5 * (4 (string len) + 20 (chars)) = 4 + 5 * 24 = 4 + 120 = 124
    pub const MAX_SIZE: usize = 32 + 32 + 33 + (4 + 60) + (4 + 500) + (4 + 300) + (4 + 5 * (4+20)) + 8 + 1 + 1 + 8 + 9 + 9 + (4 + 500) + 1 + 80; // Added 80 padding
}

#[derive(AnchorSerialize, AnchorDeserialize, Clone, PartialEq, Eq)] // Added Eq
pub enum BountyStatus {
    Open,
    InProgress,
    Submitted,
    Completed,
    Cancelled,
    Disputed, // As per your spec, though not implemented yet
}

// THIS IS THE MISSING PIECE FOR THE COMPILER ERRORS
#[account]
pub struct BountyStats {
    pub total_bounties: u64,        // 8
    pub total_volume: u64,          // 8
    pub completed_bounties: u64,    // 8
    pub bump: u8,                   // 1
}

impl BountyStats {
    pub const MAX_SIZE: usize = 8 + 8 + 8 + 1 + 80; // Added 80 padding
}
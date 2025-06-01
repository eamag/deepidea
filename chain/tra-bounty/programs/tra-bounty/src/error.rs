// error.rs
use anchor_lang::prelude::*;

#[error_code]
pub enum ErrorCode {
    #[msg("Title too long. Max 60 characters.")]
    TitleTooLong,
    #[msg("Description too long. Max 500 characters.")]
    DescriptionTooLong,
    #[msg("Deliverables too long. Max 300 characters.")]
    DeliverablesTooLong,
    #[msg("Work submission too long. Max 500 characters.")]
    WorkSubmissionTooLong,
    #[msg("Upfront percentage too high. Max 50%.")]
    UpfrontTooHigh,
    #[msg("Invalid bounty amount. Must be greater than 0.")]
    InvalidAmount,
    #[msg("Tags array too long. Max 5 tags.")]
    TagsTooLong,
    #[msg("Individual tag too long. Max 20 characters per tag.")]
    TagTooLong,
    #[msg("Bounty is not open for claiming.")]
    BountyNotOpen,
    #[msg("Bounty has already been claimed or is not in a claimable state.")]
    BountyAlreadyClaimed,
    #[msg("Only the assigned worker can perform this action.")]
    NotBountyWorker,
    #[msg("Bounty is not in InProgress state for work submission.")]
    BountyNotInProgress,
    #[msg("Only the bounty owner can perform this action.")]
    NotBountyOwner,
    #[msg("Bounty work has not been submitted or is not in the correct state for approval.")]
    BountyNotSubmitted,
    #[msg("TRA NFT verification failed or account not provided correctly.")]
    TraNftVerificationFailed, 
    #[msg("Cannot cancel bounty in current state.")]
    CannotCancelBountyInCurrentState,
}
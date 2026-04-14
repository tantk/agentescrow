// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract AgentEscrow {
    using SafeERC20 for IERC20;

    // -------------------------------------------------------------------------
    // Types
    // -------------------------------------------------------------------------

    enum State { Created, Delivered, Released, Refunded, Disputed }

    struct Escrow {
        address buyer;
        address seller;
        address token;
        uint256 amount;
        uint256 deadline;
        bytes32 proofHash;
        State   state;
    }

    // -------------------------------------------------------------------------
    // State
    // -------------------------------------------------------------------------

    address public admin;
    uint256 public nextEscrowId;
    mapping(uint256 => Escrow) private escrows;

    // -------------------------------------------------------------------------
    // Events
    // -------------------------------------------------------------------------

    event EscrowCreated(
        uint256 indexed escrowId,
        address indexed buyer,
        address indexed seller,
        address token,
        uint256 amount,
        uint256 deadline
    );

    event ProofDelivered(uint256 indexed escrowId, bytes32 proofHash);

    event FundsReleased(uint256 indexed escrowId, address indexed seller, uint256 amount);

    event FundsRefunded(uint256 indexed escrowId, address indexed buyer, uint256 amount);

    event DisputeRaised(uint256 indexed escrowId, address indexed buyer);

    event DisputeResolved(uint256 indexed escrowId, bool releasedToSeller);

    // -------------------------------------------------------------------------
    // Modifiers
    // -------------------------------------------------------------------------

    modifier onlyBuyer(uint256 escrowId) {
        require(msg.sender == escrows[escrowId].buyer, "AgentEscrow: caller is not the buyer");
        _;
    }

    modifier onlySeller(uint256 escrowId) {
        require(msg.sender == escrows[escrowId].seller, "AgentEscrow: caller is not the seller");
        _;
    }

    modifier onlyAdmin() {
        require(msg.sender == admin, "AgentEscrow: caller is not the admin");
        _;
    }

    // -------------------------------------------------------------------------
    // Constructor
    // -------------------------------------------------------------------------

    constructor() {
        admin = msg.sender;
    }

    // -------------------------------------------------------------------------
    // External functions
    // -------------------------------------------------------------------------

    /// @notice Buyer deposits ERC20 tokens and creates a new escrow.
    /// @param seller   Address of the service provider.
    /// @param token    ERC20 token contract address.
    /// @param amount   Token amount to lock in escrow.
    /// @param timeout  Duration in seconds before the escrow can be refunded.
    /// @return id      The newly created escrow identifier.
    function createEscrow(
        address seller,
        address token,
        uint256 amount,
        uint256 timeout
    ) external returns (uint256 id) {
        require(seller != address(0), "AgentEscrow: zero seller address");
        require(token  != address(0), "AgentEscrow: zero token address");
        require(amount > 0,           "AgentEscrow: amount must be > 0");
        require(timeout > 0,          "AgentEscrow: timeout must be > 0");

        id = nextEscrowId++;

        escrows[id] = Escrow({
            buyer:     msg.sender,
            seller:    seller,
            token:     token,
            amount:    amount,
            deadline:  block.timestamp + timeout,
            proofHash: bytes32(0),
            state:     State.Created
        });

        IERC20(token).safeTransferFrom(msg.sender, address(this), amount);

        emit EscrowCreated(id, msg.sender, seller, token, amount, escrows[id].deadline);
    }

    /// @notice Seller submits proof of delivery.
    /// @param escrowId  The escrow to update.
    /// @param proofHash Hash of the off-chain delivery proof.
    function deliver(uint256 escrowId, bytes32 proofHash) external onlySeller(escrowId) {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Created,       "AgentEscrow: escrow not in Created state");
        require(block.timestamp <= e.deadline,  "AgentEscrow: deadline has passed");

        e.proofHash = proofHash;
        e.state     = State.Delivered;

        emit ProofDelivered(escrowId, proofHash);
    }

    /// @notice Buyer releases funds to the seller after delivery.
    /// @param escrowId  The escrow to release.
    function release(uint256 escrowId) external onlyBuyer(escrowId) {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Delivered, "AgentEscrow: escrow not in Delivered state");

        e.state = State.Released;

        IERC20(e.token).safeTransfer(e.seller, e.amount);

        emit FundsReleased(escrowId, e.seller, e.amount);
    }

    /// @notice Refund locked funds to buyer when deadline has passed without delivery.
    /// @param escrowId  The escrow to refund.
    function refund(uint256 escrowId) external {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Created,       "AgentEscrow: escrow not in Created state");
        require(block.timestamp > e.deadline,   "AgentEscrow: deadline has not passed");

        e.state = State.Refunded;

        IERC20(e.token).safeTransfer(e.buyer, e.amount);

        emit FundsRefunded(escrowId, e.buyer, e.amount);
    }

    /// @notice Buyer raises a dispute after delivery, locking funds until admin resolves.
    /// @param escrowId  The escrow to dispute.
    function dispute(uint256 escrowId) external onlyBuyer(escrowId) {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Delivered, "AgentEscrow: escrow not in Delivered state");

        e.state = State.Disputed;

        emit DisputeRaised(escrowId, msg.sender);
    }

    /// @notice Admin resolves a disputed escrow.
    /// @param escrowId        The disputed escrow.
    /// @param releaseToSeller True to pay the seller; false to refund the buyer.
    function resolveDispute(uint256 escrowId, bool releaseToSeller) external onlyAdmin {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Disputed, "AgentEscrow: escrow not in Disputed state");

        if (releaseToSeller) {
            e.state = State.Released;
            IERC20(e.token).safeTransfer(e.seller, e.amount);
            emit FundsReleased(escrowId, e.seller, e.amount);
        } else {
            e.state = State.Refunded;
            IERC20(e.token).safeTransfer(e.buyer, e.amount);
            emit FundsRefunded(escrowId, e.buyer, e.amount);
        }

        emit DisputeResolved(escrowId, releaseToSeller);
    }

    /// @notice Returns the full Escrow struct for a given id.
    /// @param escrowId  The escrow to query.
    function getEscrow(uint256 escrowId) external view returns (Escrow memory) {
        return escrows[escrowId];
    }
}

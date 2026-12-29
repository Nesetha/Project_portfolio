
 // SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

contract CarbonCrop {
    uint256 public constant VALIDATOR_COUNT = 5;
    uint256 public constant APPROVAL_THRESHOLD = 4;
    uint256 public constant SIMULATED_REWARD = 100;

    address public owner;
    uint256 public nextClaimId = 1;

    enum ClaimStatus {
        Pending,
        Approved,
        Rejected
    }

    struct Claim {
        address farmer;
        bytes32 evidenceHash;
        uint256 estimatedSOC;
        uint256 approvals;
        uint256 rejections;
        ClaimStatus status;
        bool exists;
    }

    mapping(address => bool) public isValidator;
    mapping(uint256 => Claim) public claims;
    mapping(uint256 => mapping(address => bool)) public hasVoted;
    mapping(address => uint256) public reputation;
    mapping(address => uint256) public simulatedRewards;

    event ValidatorAuthorized(address indexed validator);
    event ClaimSubmitted(
        uint256 indexed claimId,
        address indexed farmer,
        bytes32 evidenceHash,
        uint256 estimatedSOC
    );
    event VoteCast(
        uint256 indexed claimId,
        address indexed validator,
        bool approved
    );
    event ClaimFinalized(
        uint256 indexed claimId,
        ClaimStatus status
    );
    event RewardRecorded(address indexed farmer, uint256 amount);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier onlyValidator() {
        require(isValidator[msg.sender], "Not an authorized validator");
        _;
    }

    constructor(address[5] memory validators) {
        owner = msg.sender;

        for (uint256 i = 0; i < VALIDATOR_COUNT; i++) {
            address validator = validators[i];
            require(validator != address(0), "Zero validator address");

            for (uint256 j = 0; j < i; j++) {
                require(
                    validators[j] != validator,
                    "Duplicate validator"
                );
            }

            isValidator[validator] = true;
            emit ValidatorAuthorized(validator);
        }
    }

    function submitClaim(
        bytes32 evidenceHash,
        uint256 estimatedSOC
    ) external returns (uint256 claimId) {
        require(evidenceHash != bytes32(0), "Empty evidence hash");
        require(estimatedSOC > 0, "SOC estimate must be positive");

        claimId = nextClaimId++;

        claims[claimId] = Claim({
            farmer: msg.sender,
            evidenceHash: evidenceHash,
            estimatedSOC: estimatedSOC,
            approvals: 0,
            rejections: 0,
            status: ClaimStatus.Pending,
            exists: true
        });

        emit ClaimSubmitted(
            claimId,
            msg.sender,
            evidenceHash,
            estimatedSOC
        );
    }

    function vote(
        uint256 claimId,
        bool approve
    ) external onlyValidator {
        Claim storage claim = claims[claimId];

        require(claim.exists, "Claim does not exist");
        require(claim.status == ClaimStatus.Pending, "Claim finalized");
        require(!hasVoted[claimId][msg.sender], "Already voted");

        hasVoted[claimId][msg.sender] = true;

        if (approve) {
            claim.approvals++;
            reputation[msg.sender]++;
        } else {
            claim.rejections++;
        }

        emit VoteCast(claimId, msg.sender, approve);

        if (claim.approvals >= APPROVAL_THRESHOLD) {
            claim.status = ClaimStatus.Approved;
            simulatedRewards[claim.farmer] += SIMULATED_REWARD;

            emit ClaimFinalized(claimId, claim.status);
            emit RewardRecorded(claim.farmer, SIMULATED_REWARD);
        } else if (
            claim.rejections > VALIDATOR_COUNT - APPROVAL_THRESHOLD
        ) {
            claim.status = ClaimStatus.Rejected;
            emit ClaimFinalized(claimId, claim.status);
        }
    }

    function getClaim(
        uint256 claimId
    ) external view returns (Claim memory) {
        require(claims[claimId].exists, "Claim does not exist");
        return claims[claimId];
    }
}

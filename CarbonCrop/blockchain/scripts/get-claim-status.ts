
import { network } from "hardhat";

const CONTRACT_ADDRESS =
  "0x5FbDB2315678afecb367f032d93F642f64180aa3";

async function main() {
  const rawClaimId = process.env.CARBONCROP_CLAIM_ID;

  if (!rawClaimId || !/^\d+$/.test(rawClaimId)) {
    throw new Error("Set CARBONCROP_CLAIM_ID to a valid claim ID.");
  }

  const claimId = BigInt(rawClaimId);
  const { ethers } = await network.connect();

  const contract = await ethers.getContractAt(
    "CarbonCrop",
    CONTRACT_ADDRESS
  );

  const claim = await contract.getClaim(claimId);
  const reward = await contract.simulatedRewards(claim.farmer);

  const statusNames = ["Pending", "Approved", "Rejected"];
  const result = {
    claimId: claimId.toString(),
    farmer: claim.farmer,
    evidenceHash: claim.evidenceHash,
    estimatedSOCStored: claim.estimatedSOC.toString(),
    approvals: Number(claim.approvals),
    rejections: Number(claim.rejections),
    status: statusNames[Number(claim.status)] ?? "Unknown",
    simulatedRewardBalance: reward.toString(),
  };

  console.log("CARBONCROP_STATUS_JSON:" + JSON.stringify(result));
}

main().catch((error) => {
  console.error("Could not read claim status:", error);
  process.exitCode = 1;
});


import { network } from "hardhat";

const CONTRACT_ADDRESS =
  "0x5FbDB2315678afecb367f032d93F642f64180aa3";

async function main() {
  const rawClaimId = process.env.CARBONCROP_CLAIM_ID;

  if (!rawClaimId || !/^\d+$/.test(rawClaimId)) {
    throw new Error(
      "Set CARBONCROP_CLAIM_ID to the claim ID you want to vote on."
    );
  }

  const claimId = BigInt(rawClaimId);
  const { ethers } = await network.connect();
  const signers = await ethers.getSigners();

  const contract = await ethers.getContractAt(
    "CarbonCrop",
    CONTRACT_ADDRESS
  );

  console.log(`Processing claim ${claimId}...`);

  for (let i = 1; i <= 4; i++) {
    const validator = signers[i];
    const address = await validator.getAddress();

    const alreadyVoted = await contract.hasVoted(claimId, address);

    if (alreadyVoted) {
      console.log(`Validator ${i} already voted: ${address}`);
      continue;
    }

    const claim = await contract.getClaim(claimId);

    // Stop if the claim has already reached a final status.
    if (Number(claim.status) !== 0) {
      console.log("Claim already finalized. Stopping votes.");
      break;
    }

    const validatorContract = contract.connect(validator);

    console.log(`Validator ${i} approving...`);
    const tx = await validatorContract.vote(claimId, true);
    const receipt = await tx.wait();

    if (!receipt || receipt.status !== 1) {
      throw new Error(`Validator ${i}'s vote failed.`);
    }

    console.log(`Vote confirmed: ${receipt.hash}`);
  }

  const finalClaim = await contract.getClaim(claimId);

  console.log("\n--- FINAL CLAIM STATUS ---");
  console.log("Claim ID:", claimId.toString());
  console.log("Farmer:", finalClaim.farmer);
  console.log("Approvals:", finalClaim.approvals.toString());
  console.log("Rejections:", finalClaim.rejections.toString());

  const statusNames = ["Pending", "Approved", "Rejected"];
  console.log(
    "Status:",
    statusNames[Number(finalClaim.status)] ?? "Unknown"
  );

  const reward = await contract.simulatedRewards(finalClaim.farmer);
  console.log("Farmer's simulated reward:", reward.toString());
}

main().catch((error) => {
  console.error("Validator voting failed:", error);
  process.exitCode = 1;
});

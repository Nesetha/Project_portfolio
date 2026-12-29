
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
  const signers = await ethers.getSigners();

  const contract = await ethers.getContractAt(
    "CarbonCrop",
    CONTRACT_ADDRESS
  );

  for (let i = 1; i <= 2; i++) {
    const validator = signers[i];
    const address = await validator.getAddress();

    const claimBefore = await contract.getClaim(claimId);

    if (Number(claimBefore.status) !== 0) {
      console.log("Claim already finalized; stopping.");
      break;
    }

    if (await contract.hasVoted(claimId, address)) {
      console.log(`Validator ${i} has already voted; skipping.`);
      continue;
    }

    console.log(`Validator ${i} rejecting claim ${claimId}...`);

    const tx = await contract
      .connect(validator)
      .vote(claimId, false);

    const receipt = await tx.wait();

    if (!receipt || receipt.status !== 1) {
      throw new Error(`Validator ${i}'s rejection failed.`);
    }

    console.log("Confirmed:", receipt.hash);
  }

  const claim = await contract.getClaim(claimId);
  const names = ["Pending", "Approved", "Rejected"];

  console.log("\n--- REJECTION TEST RESULT ---");
  console.log("Claim ID:", claimId.toString());
  console.log("Approvals:", claim.approvals.toString());
  console.log("Rejections:", claim.rejections.toString());
  console.log("Status:", names[Number(claim.status)]);
}

main().catch((error) => {
  console.error("Rejection test failed:", error);
  process.exitCode = 1;
});

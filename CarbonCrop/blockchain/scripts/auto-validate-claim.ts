import { network } from "hardhat";

const CONTRACT_ADDRESS =
  "0x5FbDB2315678afecb367f032d93F642f64180aa3";

async function main() {
  const rawClaimId = process.env.CARBONCROP_CLAIM_ID;
  const rawDecision = process.env.CARBONCROP_VALIDATION_APPROVE;

  if (!rawClaimId || !/^\d+$/.test(rawClaimId)) {
    throw new Error("A valid claim ID is required.");
  }

  if (rawDecision !== "true" && rawDecision !== "false") {
    throw new Error("A validation decision is required.");
  }

  const claimId = BigInt(rawClaimId);
  const approve = rawDecision === "true";

  const { ethers } = await network.connect();
  const signers = await ethers.getSigners();

  const contract = await ethers.getContractAt(
    "CarbonCrop",
    CONTRACT_ADDRESS
  );

  console.log(
    `Claim ${claimId}: ${approve ? "APPROVE" : "REJECT"}`
  );

  // Valid claims receive four simulated approval votes.
  // Failed screening receives two rejection votes.
  const validatorIndexes = approve ? [1, 2, 3, 4] : [1, 2];

  for (const i of validatorIndexes) {
    const validator = signers[i];
    const address = await validator.getAddress();

    const claim = await contract.getClaim(claimId);

    if (Number(claim.status) !== 0) {
      console.log("Claim already finalized; stopping.");
      break;
    }

    if (await contract.hasVoted(claimId, address)) {
      console.log(`Validator ${i} already voted; skipping.`);
      continue;
    }

    const tx = await contract
      .connect(validator)
      .vote(claimId, approve);

    const receipt = await tx.wait();

    if (!receipt || receipt.status !== 1) {
      throw new Error(`Validator ${i}'s vote failed.`);
    }

    console.log(
      `Validator ${i}: ${approve ? "approved" : "rejected"}`
    );
  }

  const claim = await contract.getClaim(claimId);
  const statuses = ["Pending", "Approved", "Rejected"];

  console.log("Claim ID:", claimId.toString());
  console.log("Approvals:", claim.approvals.toString());
  console.log("Rejections:", claim.rejections.toString());
  console.log("Status:", statuses[Number(claim.status)]);
}

main().catch((error) => {
  console.error("Automatic validation failed:", error);
  process.exitCode = 1;
});
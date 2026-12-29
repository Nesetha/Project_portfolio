
import { network } from "hardhat";

const CONTRACT_ADDRESS =
  "0x5FbDB2315678afecb367f032d93F642f64180aa3";

async function main() {
  const evidenceHash = process.env.CARBONCROP_EVIDENCE_HASH;
  const socEstimate = process.env.CARBONCROP_SOC_ESTIMATE;

  if (!evidenceHash || !/^0x[0-9a-fA-F]{64}$/.test(evidenceHash)) {
    throw new Error(
      "Provide CARBONCROP_EVIDENCE_HASH as a 32-byte hex hash."
    );
  }

  if (
    !socEstimate ||
    !Number.isFinite(Number(socEstimate)) ||
    Number(socEstimate) <= 0
  ) {
    throw new Error("Provide a valid positive SOC estimate in g/kg.");
  }

  // The contract accepts uint256. Store SOC to one decimal place:
  // 36.04 g/kg becomes 360 (36.0 g/kg at contract precision).
  const estimatedSOC = BigInt(
    Math.round(Number(socEstimate) * 10)
  );

  const { ethers } = await network.connect();
  const [farmer] = await ethers.getSigners();

  const contract = await ethers.getContractAt(
    "CarbonCrop",
    CONTRACT_ADDRESS,
    farmer
  );

  const claimId = await contract.nextClaimId();

  console.log("Submitting CarbonCrop claim...");
  console.log("Farmer:", await farmer.getAddress());
  console.log("Claim ID:", claimId.toString());
  console.log("Evidence hash:", evidenceHash);
  console.log("SOC estimate (g/kg):", socEstimate);
  console.log("SOC stored (tenths of g/kg):", estimatedSOC.toString());

  const tx = await contract.submitClaim(evidenceHash, estimatedSOC);
  console.log("Transaction submitted:", tx.hash);

  const receipt = await tx.wait();

  if (!receipt || receipt.status !== 1) {
    throw new Error("Claim transaction failed.");
  }

  const claim = await contract.getClaim(claimId);

  console.log("\nClaim successfully recorded on-chain!");
  console.log("Transaction hash:", receipt.hash);
  console.log("Block number:", receipt.blockNumber);
  console.log("Stored farmer:", claim.farmer);
  console.log("Stored evidence hash:", claim.evidenceHash);
  console.log("Stored SOC value:", claim.estimatedSOC.toString());
  console.log("Approvals:", claim.approvals.toString());
  console.log("Rejections:", claim.rejections.toString());
  console.log("Status:", claim.status.toString(), "(0 = Pending)");
}

main().catch((error) => {
  console.error("Claim submission failed:", error);
  process.exitCode = 1;
});

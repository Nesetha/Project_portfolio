
import { network } from "hardhat";

const CONTRACT_ADDRESS =
  "0x5FbDB2315678afecb367f032d93F642f64180aa3";

async function main() {
  const { ethers } = await network.connect();

  const contract = await ethers.getContractAt(
    "CarbonCrop",
    CONTRACT_ADDRESS
  );

  const balance = await contract.simulatedRewards(
    "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
  );

  const nextClaimId = await contract.nextClaimId();

  console.log("\nACTUAL FARMER REWARD BALANCE:", balance.toString());
  console.log("TOTAL CLAIMS CREATED:", (Number(nextClaimId) - 1));

  for (let id = 1; id < Number(nextClaimId); id++) {
    const claim = await contract.getClaim(id);

    const status = ["Pending", "Approved", "Rejected"][
      Number(claim.status)
    ];

    console.log({
      claimId: id,
      farmer: claim.farmer,
      status,
      approvals: Number(claim.approvals),
      rejections: Number(claim.rejections),
      estimatedSOCStored: claim.estimatedSOC.toString(),
    });
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

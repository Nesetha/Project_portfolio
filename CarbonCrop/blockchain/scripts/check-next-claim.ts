
import { network } from "hardhat";

const CONTRACT_ADDRESS =
  "0x5FbDB2315678afecb367f032d93F642f64180aa3";

async function main() {
  const { ethers } = await network.connect();

  const contract = await ethers.getContractAt(
    "CarbonCrop",
    CONTRACT_ADDRESS
  );

  const nextClaimId = await contract.nextClaimId();

  console.log("Next claim ID:", nextClaimId.toString());
  console.log(
    "Existing claim IDs are from 1 to",
    (nextClaimId - 1n).toString()
  );
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

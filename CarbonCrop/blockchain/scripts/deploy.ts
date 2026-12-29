
import { network } from "hardhat";

async function main() {
  const { ethers } = await network.connect();
  const signers = await ethers.getSigners();

  if (signers.length < 6) {
    throw new Error("Need one deployer and five validator accounts.");
  }

  const validators = await Promise.all(
    signers.slice(1, 6).map((signer) => signer.getAddress())
  );

  const validatorAddresses: [string, string, string, string, string] = [
    validators[0],
    validators[1],
    validators[2],
    validators[3],
    validators[4],
  ];

  const factory = await ethers.getContractFactory("CarbonCrop");
  const contract = await factory.deploy(validatorAddresses);

  await contract.waitForDeployment();

  console.log("CarbonCrop deployed successfully!");
  console.log("Network: local Hardhat network");
  console.log("Contract address:", await contract.getAddress());
  console.log("Owner:", await signers[0].getAddress());
  console.log("Authorized validators:");

  for (let i = 0; i < validators.length; i++) {
    console.log(`${i + 1}. ${validators[i]}`);
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

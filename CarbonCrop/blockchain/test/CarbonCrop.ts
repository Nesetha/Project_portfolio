import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { network } from "hardhat";
import { keccak256, toUtf8Bytes } from "ethers";

describe("CarbonCrop", async function () {
  const { ethers } = await network.connect();

  async function deployCarbonCrop() {
    const signers = await ethers.getSigners();
    const validators = signers.slice(1, 6);
    const validatorAddresses = await Promise.all(
      validators.map((v) => v.getAddress())
    ) as [string, string, string, string, string];

    const factory = await ethers.getContractFactory("CarbonCrop");
    const contract = await factory.deploy(validatorAddresses);
    await contract.waitForDeployment();

    return { contract, signers, validators };
  }

  it("approves a claim after four validators approve", async function () {
    const { contract, signers, validators } = await deployCarbonCrop();
    const evidenceHash = keccak256(toUtf8Bytes("evidence-document-1"));

    await contract.connect(signers[0]).submitClaim(evidenceHash, 250);
    const claimId = 1n;

    for (const validator of validators.slice(0, 4)) {
      await contract.connect(validator).vote(claimId, true);
    }

    const claim = await contract.getClaim(claimId);
    assert.equal(claim.status, 1n); // Approved
    assert.equal(claim.approvals, 4n);
    assert.equal(await contract.simulatedRewards(await signers[0].getAddress()), 100n);
  });

  it("rejects a duplicate vote", async function () {
    const { contract, signers, validators } = await deployCarbonCrop();
    const evidenceHash = keccak256(toUtf8Bytes("evidence-document-2"));

    await contract.connect(signers[0]).submitClaim(evidenceHash, 250);
    await contract.connect(validators[0]).vote(1n, true);

    await assert.rejects(
      contract.connect(validators[0]).vote(1n, true),
      /Already voted/
    );
  });

  it("blocks an unauthorized voter", async function () {
    const { contract, signers, validators } = await deployCarbonCrop();
    const evidenceHash = keccak256(toUtf8Bytes("evidence-document-3"));

    await contract.connect(signers[0]).submitClaim(evidenceHash, 250);

    await assert.rejects(
      contract.connect(signers[6]).vote(1n, true),
      /Not an authorized validator/
    );
  });

  it("rejects a claim when two validators reject", async function () {
    const { contract, signers, validators } = await deployCarbonCrop();
    const evidenceHash = keccak256(toUtf8Bytes("evidence-document-4"));

    await contract.connect(signers[0]).submitClaim(evidenceHash, 250);
    await contract.connect(validators[0]).vote(1n, false);
    await contract.connect(validators[1]).vote(1n, false);

    const claim = await contract.getClaim(1n);
    assert.equal(claim.status, 2n); // Rejected
  });
});

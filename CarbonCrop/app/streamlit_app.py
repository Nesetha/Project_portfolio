import sys
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
import streamlit as st
# ============================================================
# 1. PATHS AND MODEL IMPORTS
# ============================================================
ROOT = Path(__file__).resolve().parents[1]
BLOCKCHAIN_DIR = ROOT / "blockchain"
sys.path.insert(0, str(ROOT))
from ml.predict_soc import predict_soc
from ml.validate_evidence import validate_image_evidence
CONTRACT_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
# ============================================================
# 2. BLOCKCHAIN HELPERS
# ============================================================
def run_blockchain_script(script_name, claim_id, extra_env=None):
    """Execute an existing Hardhat script on localhost."""
    env = os.environ.copy()
    env["CARBONCROP_CLAIM_ID"] = str(claim_id)
    if extra_env:
        env.update(extra_env)
    command = (
        f"npx hardhat run scripts/{script_name} "
        "--network localhost"
    )
    process = subprocess.run(
        command,
        cwd=str(BLOCKCHAIN_DIR),
        env=env,
        capture_output=True,
        text=True,
        shell=True,
        timeout=180,
    )
    if process.returncode != 0:
        raise RuntimeError(
            process.stderr or process.stdout
            or f"Blockchain script failed: {script_name}"
        )
    return process.stdout
def get_claim_status(claim_id):
    """Fetch the actual claim state from the smart contract."""
    output = run_blockchain_script(
        "get-claim-status.ts",
        claim_id,
    )
    prefix = "CARBONCROP_STATUS_JSON:"
    for line in output.splitlines():
        if line.startswith(prefix):
            return json.loads(line[len(prefix):])
    raise RuntimeError(
        "Could not parse blockchain claim status."
    )
def submit_blockchain_claim(evidence_hash, estimated_soc):
    """Submit the evidence hash and SOC estimate to the contract."""
    env = os.environ.copy()
    env["CARBONCROP_EVIDENCE_HASH"] = evidence_hash
    env["CARBONCROP_SOC_ESTIMATE"] = str(estimated_soc)
    command = (
        "npx hardhat run scripts/submit-claim.ts "
        "--network localhost"
    )
    process = subprocess.run(
        command,
        cwd=str(BLOCKCHAIN_DIR),
        env=env,
        capture_output=True,
        text=True,
        shell=True,
        timeout=180,
    )
    if process.returncode != 0:
        raise RuntimeError(
            process.stderr or process.stdout
            or "Blockchain claim submission failed."
        )
    output = process.stdout
    tx_match = re.search(
        r"Transaction submitted:\s*(0x[a-fA-F0-9]+)",
        output,
    )
    claim_match = re.search(
        r"Claim ID:\s*(\d+)",
        output,
    )
    block_match = re.search(
        r"Block number:\s*(\d+)",
        output,
    )
    if not tx_match or not claim_match:
        raise RuntimeError(
            "Claim may have been submitted, but its details "
            "could not be parsed. Check the Hardhat terminal "
            "before retrying."
        )
    return {
        "claim_id": claim_match.group(1),
        "transaction_hash": tx_match.group(1),
        "block_number": (
            block_match.group(1)
            if block_match
            else "Confirmed"
        ),
        "output": output,
    }
# ============================================================
# 3. SOIL PARAMETER SCREENING
# ============================================================
def validate_soil_parameters(details, estimated_soc):
    """
    Illustrative screening rules for the academic prototype.
    These are not scientifically validated universal soil limits.
    """
    issues = []
    ph = details["pH.soil1"]
    temperature = details["average annual temperature"]
    precipitation = details["average annual precipitation"]
    duration = details["exp_year"]
    if not 3.5 <= ph <= 9.5:
        issues.append(
            "Soil pH is outside the configured screening range."
        )
    if not -5 <= temperature <= 50:
        issues.append(
            "Annual temperature is outside the configured screening range."
        )
    if not 50 <= precipitation <= 5000:
        issues.append(
            "Annual precipitation is outside the configured screening range."
        )
    if duration < 1:
        issues.append(
            "Experiment duration must be at least one year."
        )
    if not 0 < estimated_soc <= 100:
        issues.append(
            "SOC estimate is outside the configured screening range."
        )
    return {
        "passed": len(issues) == 0,
        "issues": issues,
    }
# ============================================================
# 4. AUTOMATIC VOTING
# ============================================================
def record_automatic_decision(claim_id, approve):
    """
    Ask the local validator simulation to vote according to
    the completed screening decision.
    """
    output = run_blockchain_script(
        "auto-validate-claim.ts",
        claim_id,
        {
            "CARBONCROP_VALIDATION_APPROVE":
                str(approve).lower()
        },
    )
    return output
# ============================================================
# 5. PAGE CONFIGURATION
# ============================================================
st.set_page_config(
    page_title="CarbonCrop",
    page_icon="🌱",
    layout="wide",
)
st.title("🌱 CarbonCrop")
st.subheader("Prove Your Carbon. Earn Your Impact.")
st.write(
    "A decentralized framework for agricultural carbon claims "
    "using machine learning and blockchain-based validation."
)
st.divider()
# ============================================================
# 6. SOIL ASSESSMENT FORM
# ============================================================
st.header("Soil Assessment")
with st.form("soil_assessment"):
    st.write(
        "Enter the soil details and upload supporting evidence."
    )
    evidence_file = st.file_uploader(
        "Upload agricultural evidence",
        type=["pdf", "png", "jpg", "jpeg", "csv", "txt"],
        help=(
            "The SHA-256 hash of the uploaded file is recorded "
            "on the local blockchain. A hash does not verify "
            "the contents or authenticity of the evidence."
        ),
    )
    col1, col2, col3 = st.columns(3)
    with col1:
        country = st.text_input(
            "Country",
            value="India",
        )
        crop = st.selectbox(
            "Crop",
            [
                "Rice",
                "Wheat",
                "Maize",
                "Sugarcane",
                "Millet",
                "Legumes",
                "Vegetables",
            ],
        )
        soil_type = st.selectbox(
            "Soil type",
            [
                "Sandy",
                "Loamy",
                "Clayey",
                "Silty",
                "Peaty",
            ],
        )
        depth = st.selectbox(
            "Soil depth",
            [
                "0-10",
                "10-20",
                "20-30",
                "30-50",
            ],
        )
    with col2:
        ph = st.number_input(
            "Soil pH",
            min_value=0.0,
            max_value=14.0,
            value=6.5,
            step=0.1,
        )
        temperature = st.number_input(
            "Average annual temperature (°C)",
            min_value=-10.0,
            max_value=60.0,
            value=27.0,
            step=0.5,
        )
        precipitation = st.number_input(
            "Average annual precipitation (mm)",
            min_value=0.0,
            max_value=10000.0,
            value=1200.0,
            step=50.0,
        )
        elevation = st.number_input(
            "Average elevation (m)",
            min_value=-500.0,
            max_value=9000.0,
            value=100.0,
            step=10.0,
        )
    with col3:
        year = st.number_input(
            "Observation year",
            min_value=1900,
            max_value=2100,
            value=2025,
            step=1,
        )
        exp_year = st.number_input(
            "Experiment duration (years)",
            min_value=0,
            max_value=200,
            value=5,
            step=1,
        )
        descriptor = st.text_input(
            "Main soil descriptor",
            value="Demo",
        )
        labmethod = st.text_input(
            "Laboratory method",
            value="Demo",
        )
    submitted = st.form_submit_button(
        "Estimate SOC & Submit Claim",
        type="primary",
        use_container_width=True,
    )
# ============================================================
# 7. SUBMIT, SCREEN, AND AUTOMATICALLY PROCESS THE CLAIM
# ============================================================
if submitted:
    if evidence_file is None:
        st.error("Please upload an evidence file.")
        st.stop()
    if not (BLOCKCHAIN_DIR / "hardhat.config.ts").exists():
        st.error(
            "Hardhat configuration was not found. "
            "Check the blockchain project folder."
        )
        st.stop()
    details = {
        "year": int(year),
        "exp_year": int(exp_year),
        "pH.soil1": float(ph),
        "average annual temperature": float(temperature),
        "average annual precipitation": float(precipitation),
        "average elevation": float(elevation),
        "country": country.strip() or "Unknown",
        "main_descriptor": descriptor.strip() or "Unknown",
        "depth": depth,
        "labmethod": labmethod.strip() or "Unknown",
        "crop": crop,
        "soil type": soil_type,
    }
    try:
        file_bytes = evidence_file.getvalue()
        evidence_hash = (
            "0x" + hashlib.sha256(file_bytes).hexdigest()
        )
        # -------------------- SOC PREDICTION --------------------
        with st.spinner("Generating SOC estimate..."):
            result = predict_soc(details)
        estimated_soc = float(
            result["estimated_soc_g_kg"]
        )
        st.subheader("Assessment Result")
        result_col, prediction_col = st.columns(2)
        with result_col:
            st.metric(
                "Estimated SOC Concentration",
                f"{estimated_soc:.2f} g/kg",
            )
        with prediction_col:
            st.metric(
                "Assessment Status",
                "Prediction Complete",
            )
        st.caption(f"Evidence file: {evidence_file.name}")
        # -------------------- PARAMETER SCREENING --------------------
        with st.spinner("Checking soil parameters..."):
            parameter_result = validate_soil_parameters(
                details,
                estimated_soc,
            )
        st.subheader("Soil Parameter Validation")
        if parameter_result["passed"]:
            st.success("Soil parameter screening passed.")
        else:
            st.error("Soil parameter screening failed.")
            for issue in parameter_result["issues"]:
                st.write(f"- {issue}")
        # -------------------- EVIDENCE SCREENING --------------------
        with st.spinner(
            "Screening uploaded evidence for relevance..."
        ):
            evidence_result = validate_image_evidence(
                file_bytes,
                evidence_file.name,
            )
        st.subheader("Evidence Content Validation")
        if evidence_result.get("label"):
            st.write(
                "Detected category: "
                f"{evidence_result['label']}"
            )
        if evidence_result.get("score") is not None:
            st.write(
                "Classifier score: "
                f"{evidence_result['score']:.2%}"
            )
        if evidence_result["status"] == "manual_review":
            st.warning(evidence_result["reason"])
        elif evidence_result["relevant"]:
            st.success(evidence_result["reason"])
        else:
            st.error(evidence_result["reason"])
        # -------------------- BLOCKCHAIN SUBMISSION --------------------
        st.caption("SHA-256 evidence hash")
        st.code(evidence_hash, language=None)
        with st.spinner("Submitting claim to the blockchain..."):
            submission = submit_blockchain_claim(
                evidence_hash,
                estimated_soc,
            )
        claim_id = submission["claim_id"]
        st.session_state["carboncrop_last_assessment"] = {
            "soil_details": details,
            "prediction": result,
            "evidence_hash": evidence_hash,
            "claim_id": claim_id,
            "transaction_hash": submission["transaction_hash"],
            "block_number": submission["block_number"],
            "evidence_filename": evidence_file.name,
        }
        st.success("Claim submitted to the blockchain.")
        st.write(f"**Claim ID:** {claim_id}")
        st.write(f"**Block:** {submission['block_number']}")
        st.caption("Submission transaction")
        st.code(
            submission["transaction_hash"],
            language=None,
        )
        # -------------------- AUTOMATED DECISION GATE --------------------
        # This is an academic prototype. The classifier checks relevance,
        # not authenticity or proof of real-world carbon sequestration.
        evidence_status = evidence_result.get("status")
        evidence_relevant = evidence_result.get("relevant")
        if not parameter_result["passed"]:
            st.subheader("Automated Decision")
            st.warning(
                "Soil parameter screening failed. Sending simulated rejection votes."
            )
            vote_output = record_automatic_decision(claim_id, approve=False)
            st.code(vote_output, language="text")
        elif evidence_status == "screened" and evidence_relevant is False:
            st.subheader("Automated Decision")
            st.error(
                "Evidence was classified as unrelated. Sending simulated rejection votes."
            )
            vote_output = record_automatic_decision(claim_id, approve=False)
            st.code(vote_output, language="text")
        elif evidence_status == "screened" and evidence_relevant is True:
            st.subheader("Automated Decision")
            st.success(
                "Soil parameters passed and evidence appears relevant. "
                "Submitting the simulated four-validator approval votes."
            )
            vote_output = record_automatic_decision(claim_id, approve=True)
            st.code(vote_output, language="text")
        else:
            st.subheader("Review Required")
            st.warning(
                "Evidence screening is inconclusive or unavailable. "
                "The claim remains Pending; no automatic votes were cast."
            )
    except Exception as exc:
        st.error(f"An error occurred while processing the claim: {exc}")
        st.stop()
# ============================================================
# 8. BLOCKCHAIN STATUS DASHBOARD
# ============================================================
st.divider()
st.header("Blockchain Status")
last_assessment = st.session_state.get(
    "carboncrop_last_assessment"
)
if last_assessment and last_assessment.get("claim_id"):
    claim_id = last_assessment["claim_id"]
    st.write(f"**Claim ID:** {claim_id}")
    if st.button(
        "Refresh Claim Status",
        use_container_width=True,
    ):
        st.session_state["carboncrop_force_refresh"] = True
    try:
        status = get_claim_status(claim_id)

        # Professional CarbonCrop dashboard styling
        st.markdown(
            """
            <style>
            .cc-metric-card {
                background: rgba(128, 128, 128, 0.08);
                border: 1px solid rgba(128, 128, 128, 0.22);
                border-radius: 12px;
                padding: 18px 14px;
                min-height: 116px;
                text-align: center;
            }
            .cc-metric-label {
                color: #9CA3AF;
                font-size: 13px;
                margin-bottom: 10px;
            }
            .cc-metric-value {
                font-size: 26px;
                font-weight: 650;
                line-height: 1.25;
                overflow-wrap: anywhere;
            }
            .cc-panel {
                background: rgba(128, 128, 128, 0.07);
                border: 1px solid rgba(128, 128, 128, 0.2);
                border-radius: 12px;
                padding: 18px;
                margin: 8px 0 16px 0;
            }
            .cc-panel-title {
                font-size: 17px;
                font-weight: 650;
                margin-bottom: 14px;
            }
            .cc-small-label {
                color: #9CA3AF;
                font-size: 12px;
                margin-bottom: 4px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        claim_status = status["status"]
        status_color = (
            "#22C55E" if claim_status == "Approved"
            else "#EF4444" if claim_status == "Rejected"
            else "#F59E0B"
        )
        claim_reward = 100 if claim_status == "Approved" else 0

        # Three matching metric cards
        status_col, claim_col, balance_col = st.columns(3, gap="medium")

        with status_col:
            st.markdown(
                "<div class='cc-metric-card'>"
                "<div class='cc-metric-label'>Claim Status</div>"
                f"<div class='cc-metric-value' style='color:{status_color}'>"
                f"{claim_status}</div></div>",
                unsafe_allow_html=True,
            )

        with claim_col:
            st.markdown(
                "<div class='cc-metric-card'>"
                "<div class='cc-metric-label'>Reward for This Claim</div>"
                f"<div class='cc-metric-value'>{claim_reward} units</div>"
                "</div>",
                unsafe_allow_html=True,
            )

        with balance_col:
            st.markdown(
                "<div class='cc-metric-card'>"
                "<div class='cc-metric-label'>Farmer's Reward Balance</div>"
                f"<div class='cc-metric-value' style='color:#22C55E'>"
                f"{status['simulatedRewardBalance']} units</div></div>",
                unsafe_allow_html=True,
            )

        st.markdown("")

        # Validator consensus panel
        with st.container(border=True):
            st.markdown("#### Validator Consensus")
            approval_col, rejection_col = st.columns(2, gap="large")

            with approval_col:
                st.metric(
                    "Approvals",
                    f"{status['approvals']} / 4 required",
                )

            with rejection_col:
                st.metric(
                    "Rejections",
                    str(status["rejections"]),
                    delta=(
                        "Claim rejected"
                        if claim_status == "Rejected"
                        else None
                    ),
                    delta_color="inverse",
                )

            st.progress(
                min(float(status["approvals"]) / 4.0, 1.0)
            )

        # On-chain details are expandable to keep the dashboard tidy.
        with st.expander("On-chain Details", expanded=False):
            detail_col, soc_col = st.columns([2, 1], gap="large")

            with detail_col:
                st.caption("Evidence SHA-256 hash")
                st.code(status["evidenceHash"], language=None)

                st.caption("Farmer wallet address")
                st.code(status["farmer"], language=None)

            with soc_col:
                st.caption("Stored SOC")
                st.metric(
                    "SOC concentration",
                    f"{int(status['estimatedSOCStored']) / 10:.1f} g/kg",
                )

        if claim_status == "Approved":
            st.success("This claim was approved by the smart contract.")
        elif claim_status == "Rejected":
            st.error("This claim was rejected by the smart contract.")
        else:
            st.info("This claim is awaiting validator decisions.")

    except (
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as exc:
        st.error(
            f"Unable to retrieve blockchain status: {exc}"
        )
else:
    st.info(
        "Submit a soil assessment to view its blockchain status."
    )
# ============================================================
# 9. FOOTER
# ============================================================
st.divider()
st.caption(
    "CarbonCrop | Academic Prototype | Simulated Rewards Only"
)

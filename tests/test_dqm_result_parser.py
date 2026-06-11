from src.utils.dqm_result_parser import evaluate_dqm_result, parse_dqm_validation_result


def test_parse_dqm_result_all_passed():
    msg = (
        "SUCCESS: Executed 2 QCs | Pass: 2 | Fail: 0 | "
        "Internal: @DQ_OUTPUT_EXCEL/QC_Validation_20260602_042104.xlsx | "
        "S3: s3://bay-cph-cdp-prod-landing-us-east-1/PROD_DQ_CONFIG/LYNKUET_LAAD_DQ_RESULT/QC_Validation_20260602_042104.xlsx"
    )
    result = parse_dqm_validation_result(msg)
    assert result["parsed"] is True
    assert result["executed"] == 2
    assert result["pass"] == 2
    assert result["fail"] == 0
    assert result["validation_passed"] is True


def test_parse_dqm_result_failures():
    msg = (
        "SUCCESS: Executed 2 QCs | Pass: 0 | Fail: 2 | "
        "Internal: @DQ_OUTPUT_EXCEL/QC_Validation_20260602_042104.xlsx | "
        "S3: s3://bay-cph-cdp-prod-landing-us-east-1/PROD_DQ_CONFIG/LYNKUET_LAAD_DQ_RESULT/QC_Validation_20260602_042104.xlsx"
    )
    result = parse_dqm_validation_result(msg)
    assert result["parsed"] is True
    assert result["executed"] == 2
    assert result["pass"] == 0
    assert result["fail"] == 2
    assert result["validation_passed"] is False
    assert "pass_count_mismatch" in result["reason"]


def test_evaluate_dqm_result_from_procedure_rows():
    dqm_result = {
        "status": "SUCCESS",
        "columns": ["RUN_DQM_VALIDATION"],
        "rows": [
            (
                "SUCCESS: Executed 2 QCs | Pass: 2 | Fail: 0 | Internal: @DQ_OUTPUT_EXCEL/file.xlsx | S3: s3://bucket/path",
            )
        ],
    }
    result = evaluate_dqm_result(dqm_result)
    assert result["validation_passed"] is True
    assert result["executed"] == 2
    assert result["pass"] == 2


def test_evaluate_dqm_result_procedure_error():
    dqm_result = {"status": "ERROR", "error_message": "Procedure failed"}
    result = evaluate_dqm_result(dqm_result)
    assert result["validation_passed"] is False
    assert result["reason"] == "procedure_error"

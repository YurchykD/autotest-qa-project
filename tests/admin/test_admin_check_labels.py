import allure
import json
import time


@allure.title("Admin labels: validation, create, duplicate, delete")
def test_check_labels(api_base_url, user_pair, mfa_totp, main_auth_session):
    """
    Test case: Admin labels lifecycle

    Steps:
    1. Login as main user
    2. Load existing labels
    3. Try to create label without description (expect 422)
    4. Create label with name and description (or reuse if exists)
    5. Try to create duplicate label (expect 400)
    6. Delete created label (only if created by this test)
    """
    user = user_pair["main"]
    email = user["email"]
    password = user["password"]

    # Test label data (intentionally meaningless)
    label_name = "asdtest1"
    label_description = "asdtest1"

    session, headers = main_auth_session

    # Step 1: Login
    # Step 2: Load existing labels
    with allure.step("Load existing labels"):
        response = session.get(
            f"{api_base_url}/admin/labels",
            headers=headers
        )

        allure.attach(response.text, "Existing labels response", allure.attachment_type.JSON)

        assert response.status_code == 200

        existing_labels = response.json()["payload"]
        existing_label_ids = {label["id"] for label in existing_labels}

        allure.attach(
            json.dumps({
                "existing_count": len(existing_labels),
                "existing_ids_sample": list(existing_label_ids)[:10]
            }),
            "Existing labels summary",
            allure.attachment_type.JSON
        )

    # Step 3: Try to create label without description
    with allure.step("Try to create label without description (expect 422)"):
        payload = {
            "name": label_name,
            "description": ""
        }

        response = session.post(
            f"{api_base_url}/admin/label/create",
            json=payload,
            headers=headers
        )

        allure.attach(json.dumps(payload), "Create label (invalid) payload", allure.attachment_type.JSON)
        allure.attach(response.text, "Create label (invalid) response", allure.attachment_type.JSON)

        assert response.status_code == 422
        assert "description" in response.text

    # Step 4: Create label with name and description
    created_label = None

    with allure.step("Create label with name and description"):
        payload = {
            "name": label_name,
            "description": label_description
        }

        response = session.post(
            f"{api_base_url}/admin/label/create",
            json=payload,
            headers=headers
        )

        allure.attach(json.dumps(payload), "Create label payload", allure.attachment_type.JSON)
        allure.attach(response.text, "Create label response", allure.attachment_type.JSON)

        if response.status_code == 200:
            created_label = response.json()["payload"]
        else:
            # Label already exists → reuse it
            assert response.status_code == 400
            assert response.json().get("message") == "LABEL_EXISTS"

            existing = next(
                (l for l in existing_labels if l["name"] == label_name),
                None
            )
            assert existing is not None, "LABEL_EXISTS but label not found in existing labels"
            created_label = existing

    label_id = created_label["id"]

    # Step 5: Try to create duplicate label
    with allure.step("Try to create duplicate label (expect 400)"):
        payload = {
            "name": label_name,
            "description": label_description
        }

        response = session.post(
            f"{api_base_url}/admin/label/create",
            json=payload,
            headers=headers
        )

        allure.attach(json.dumps(payload), "Duplicate label payload", allure.attachment_type.JSON)
        allure.attach(response.text, "Duplicate label response", allure.attachment_type.JSON)

        assert response.status_code == 400
        assert response.json().get("message") == "LABEL_EXISTS"

    # Step 6: Delete created label (only if created by this test)
    if label_id not in existing_label_ids:
        with allure.step("Delete label created by this test"):
            payload = {"id": label_id}

            response = session.delete(
                f"{api_base_url}/admin/label/delete",
                json=payload,
                headers=headers
            )

            allure.attach(json.dumps(payload), "Delete label payload", allure.attachment_type.JSON)
            allure.attach(response.text, "Delete label response", allure.attachment_type.JSON)

            assert response.status_code == 200
            assert response.json()["payload"] is True
    else:
        with allure.step("Skip deletion (label existed before test)"):
            allure.attach(
                json.dumps({
                    "label_id": label_id,
                    "reason": "Label existed before test run"
                }),
                "Delete skipped",
                allure.attachment_type.JSON
            )

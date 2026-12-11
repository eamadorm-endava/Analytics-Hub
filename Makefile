PROJECT_ID=prd-endava-ge-prod-01-2u00-1
REGION=us-central1


gcloud-auth:
	gcloud config unset auth/impersonate_service_account
	gcloud auth login --project $(PROJECT_ID)
	gcloud auth application-default login --project ${PROJECT_ID}


install-precommit:
	uv run pre-commit install && uv run pre-commit autoupdate

run-precommit:
	uv run pre-commit run --all-files

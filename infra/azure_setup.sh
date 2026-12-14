#!/usr/bin/env bash
# NetGuard AI - one-time provisioning of the Azure infrastructure (idempotent).
#
# Creates: resource group, Storage Account (data + models + MLflow), Azure
# Container Registry, Log Analytics workspace, Container Apps environment and
# the Container App; a service principal for GitHub Actions; and stores the
# secrets / variables in the GitHub repository.
#
# Requirements: Azure CLI (logged in: az login --tenant <id>), GitHub CLI (gh auth login).
# Usage:  bash infra/azure_setup.sh            (optionally: LOCATION=... SUFFIX=... REPO=owner/name)
set -euo pipefail
export MSYS_NO_PATHCONV=1                           # Git Bash: do not rewrite /subscriptions/... as a path

if ! command -v az >/dev/null 2>&1; then          # Git Bash on Windows
  az() { "/c/Program Files/Microsoft SDKs/Azure/CLI2/wbin/az.cmd" "$@"; }
fi

LOCATION=${LOCATION:-eastus2}                       # allowed by the Azure for Students policy
RG=${RG:-netguard-rg}
SUFFIX=${SUFFIX:-$(az group show -n "$RG" --query tags.suffix -o tsv 2>/dev/null || true)}
SUFFIX=${SUFFIX:-$(openssl rand -hex 3)}
STORAGE=netguardst${SUFFIX}
ACR=netguardacr${SUFFIX}
LAW=netguard-logs
ENV_NAME=netguard-env-std
APP=netguard-ai
SP_NAME=netguard-github-actions
REPO=${REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}

echo ">> resource group $RG ($LOCATION), suffix $SUFFIX, repo $REPO"
az extension add --name containerapp --upgrade --only-show-errors
az group create -n "$RG" -l "$LOCATION" --tags project=netguard-ai suffix="$SUFFIX" -o none

echo ">> storage account $STORAGE (datasets, log batches, models, MLflow)"
az storage account create -n "$STORAGE" -g "$RG" -l "$LOCATION" --sku Standard_LRS --kind StorageV2 \
  --min-tls-version TLS1_2 --allow-blob-public-access false -o none
CONN=$(az storage account show-connection-string -n "$STORAGE" -g "$RG" -o tsv)
for c in netguard-data netguard-models; do
  az storage container create -n "$c" --connection-string "$CONN" -o none
done

echo ">> container registry $ACR"
az acr create -n "$ACR" -g "$RG" -l "$LOCATION" --sku Basic --admin-enabled true -o none
ACR_USER=$(az acr credential show -n "$ACR" --query username -o tsv)
ACR_PASS=$(az acr credential show -n "$ACR" --query "passwords[0].value" -o tsv)

echo ">> log analytics + container apps environment"
az monitor log-analytics workspace create -g "$RG" -n "$LAW" -l "$LOCATION" -o none
LAW_ID=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query customerId -o tsv)
LAW_KEY=$(az monitor log-analytics workspace get-shared-keys -g "$RG" -n "$LAW" --query primarySharedKey -o tsv)
az containerapp env show -g "$RG" -n "$ENV_NAME" -o none 2>/dev/null || \
  az containerapp env create -g "$RG" -n "$ENV_NAME" -l "$LOCATION" --environment-mode WorkloadProfiles \
    --logs-workspace-id "$LAW_ID" --logs-workspace-key "$LAW_KEY" -o none
# NOTE: --environment-mode WorkloadProfiles is required with containerapp extension >= 1.3.0b:
# the default "express" environments cannot pull images from a private registry (ACR).

echo ">> container app $APP (placeholder image until the first CD run)"
if ! az containerapp show -g "$RG" -n "$APP" -o none 2>/dev/null; then
  az containerapp create -g "$RG" -n "$APP" --environment "$ENV_NAME" \
    --image mcr.microsoft.com/k8se/quickstart:latest --target-port 80 --ingress external \
    --cpu 0.5 --memory 1.0Gi --min-replicas 0 --max-replicas 2 \
    --registry-server "$ACR.azurecr.io" --registry-username "$ACR_USER" --registry-password "$ACR_PASS" -o none
fi
FQDN=$(az containerapp show -g "$RG" -n "$APP" --query properties.configuration.ingress.fqdn -o tsv)

echo ">> service principal for GitHub Actions (contributor on $RG only)"
SUB=$(az account show --query id -o tsv)
CREDS=$(az ad sp create-for-rbac --name "$SP_NAME" --role contributor \
  --scopes "/subscriptions/$SUB/resourceGroups/$RG" --json-auth --only-show-errors)

echo ">> GitHub secrets & variables"
gh secret set AZURE_CREDENTIALS --repo "$REPO" --body "$CREDS"
gh secret set AZURE_STORAGE_CONNECTION_STRING --repo "$REPO" --body "$CONN"
gh variable set RESOURCE_GROUP --repo "$REPO" --body "$RG"
gh variable set ACR_NAME --repo "$REPO" --body "$ACR"
gh variable set CONTAINER_APP --repo "$REPO" --body "$APP"

cat > .env <<EOF
# Local developer settings (git-ignored). Load with: set -a; source .env; set +a
AZURE_STORAGE_CONNECTION_STRING="$CONN"
RESOURCE_GROUP=$RG
ACR_NAME=$ACR
CONTAINER_APP=$APP
APP_URL=https://$FQDN
EOF
echo ">> done. App URL: https://$FQDN  (local settings written to .env)"

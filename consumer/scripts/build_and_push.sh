#!/bin/bash

##############################################################################
# Build and Push Docker Image to AWS ECR
# 
# Usage: ./build_and_push.sh [OPTIONS]
# 
# Options:
#   --region REGION          AWS region (default: us-east-1)
#   --repository REPO        ECR repository name (default: session-aggregator)
#   --tag TAG                Image tag (default: latest)
#   --profile PROFILE        AWS profile to use
#   --account-id ACCOUNT     AWS account ID (auto-detected if not provided)
##############################################################################

set -e

# Default values
AWS_REGION="${AWS_REGION:-us-east-1}"
REPOSITORY_NAME="session-aggregator"
IMAGE_TAG="latest"
AWS_PROFILE=""
AWS_ACCOUNT_ID=""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --region)
            AWS_REGION="$2"
            shift 2
            ;;
        --repository)
            REPOSITORY_NAME="$2"
            shift 2
            ;;
        --tag)
            IMAGE_TAG="$2"
            shift 2
            ;;
        --profile)
            AWS_PROFILE="$2"
            shift 2
            ;;
        --account-id)
            AWS_ACCOUNT_ID="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --region REGION          AWS region (default: us-east-1)"
            echo "  --repository REPO        ECR repository name (default: session-aggregator)"
            echo "  --tag TAG                Image tag (default: latest)"
            echo "  --profile PROFILE        AWS profile to use"
            echo "  --account-id ACCOUNT     AWS account ID"
            echo "  -h, --help               Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Set AWS profile if provided
if [ -n "$AWS_PROFILE" ]; then
    export AWS_PROFILE
    echo -e "${BLUE}Using AWS profile: ${AWS_PROFILE}${NC}"
fi

# Get AWS account ID if not provided
if [ -z "$AWS_ACCOUNT_ID" ]; then
    echo -e "${BLUE}Detecting AWS account ID...${NC}"
    AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
    if [ -z "$AWS_ACCOUNT_ID" ]; then
        echo -e "${RED}Failed to detect AWS account ID. Please provide --account-id${NC}"
        exit 1
    fi
fi

# Construct ECR URI
ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
IMAGE_URI="${ECR_URI}/${REPOSITORY_NAME}:${IMAGE_TAG}"

echo -e "\n${GREEN}=== Build and Push Configuration ===${NC}"
echo -e "AWS Region:        ${YELLOW}${AWS_REGION}${NC}"
echo -e "AWS Account ID:    ${YELLOW}${AWS_ACCOUNT_ID}${NC}"
echo -e "Repository Name:   ${YELLOW}${REPOSITORY_NAME}${NC}"
echo -e "Image Tag:         ${YELLOW}${IMAGE_TAG}${NC}"
echo -e "ECR URI:           ${YELLOW}${IMAGE_URI}${NC}"
echo ""

# Confirm before proceeding
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Aborted.${NC}"
    exit 0
fi

# Step 1: Check if ECR repository exists
echo -e "\n${BLUE}Step 1: Checking ECR repository...${NC}"
if ! aws ecr describe-repositories \
    --repository-names "${REPOSITORY_NAME}" \
    --region "${AWS_REGION}" \
    >/dev/null 2>&1; then
    
    echo -e "${YELLOW}Repository '${REPOSITORY_NAME}' not found. Creating...${NC}"
    aws ecr create-repository \
        --repository-name "${REPOSITORY_NAME}" \
        --region "${AWS_REGION}" \
        --image-scanning-configuration scanOnPush=true \
        --encryption-configuration encryptionType=AES256
    
    echo -e "${GREEN}✓ Repository created${NC}"
else
    echo -e "${GREEN}✓ Repository exists${NC}"
fi

# Step 2: Authenticate Docker to ECR
echo -e "\n${BLUE}Step 2: Authenticating Docker to ECR...${NC}"
aws ecr get-login-password --region "${AWS_REGION}" | \
    docker login --username AWS --password-stdin "${ECR_URI}"
echo -e "${GREEN}✓ Docker authenticated${NC}"

# Step 3: Build Docker image
echo -e "\n${BLUE}Step 3: Building Docker image...${NC}"
docker build \
    --platform linux/amd64 \
    -t "${REPOSITORY_NAME}:${IMAGE_TAG}" \
    -t "${IMAGE_URI}" \
    --build-arg BUILDKIT_INLINE_CACHE=1 \
    .

echo -e "${GREEN}✓ Image built successfully${NC}"

# Step 4: Run security scan (optional)
echo -e "\n${BLUE}Step 4: Running basic security checks...${NC}"
docker run --rm -i hadolint/hadolint < Dockerfile || echo -e "${YELLOW}⚠ Dockerfile linting warnings (non-blocking)${NC}"

# Step 5: Push image to ECR
echo -e "\n${BLUE}Step 5: Pushing image to ECR...${NC}"
docker push "${IMAGE_URI}"
echo -e "${GREEN}✓ Image pushed successfully${NC}"

# Step 6: Tag as additional tags if needed
if [ "${IMAGE_TAG}" == "latest" ]; then
    TIMESTAMP_TAG=$(date +%Y%m%d-%H%M%S)
    TIMESTAMP_IMAGE_URI="${ECR_URI}/${REPOSITORY_NAME}:${TIMESTAMP_TAG}"
    
    echo -e "\n${BLUE}Step 6: Tagging with timestamp...${NC}"
    docker tag "${IMAGE_URI}" "${TIMESTAMP_IMAGE_URI}"
    docker push "${TIMESTAMP_IMAGE_URI}"
    echo -e "${GREEN}✓ Timestamp tag pushed: ${TIMESTAMP_TAG}${NC}"
fi

# Step 7: Get image information
echo -e "\n${BLUE}Step 7: Retrieving image information...${NC}"
IMAGE_DIGEST=$(aws ecr describe-images \
    --repository-name "${REPOSITORY_NAME}" \
    --region "${AWS_REGION}" \
    --image-ids imageTag="${IMAGE_TAG}" \
    --query 'imageDetails[0].imageDigest' \
    --output text)

IMAGE_SIZE=$(aws ecr describe-images \
    --repository-name "${REPOSITORY_NAME}" \
    --region "${AWS_REGION}" \
    --image-ids imageTag="${IMAGE_TAG}" \
    --query 'imageDetails[0].imageSizeInBytes' \
    --output text)

IMAGE_SIZE_MB=$((IMAGE_SIZE / 1024 / 1024))

echo -e "${GREEN}✓ Image deployed successfully!${NC}"
echo ""
echo -e "${GREEN}=== Deployment Summary ===${NC}"
echo -e "Image URI:         ${YELLOW}${IMAGE_URI}${NC}"
echo -e "Image Digest:      ${YELLOW}${IMAGE_DIGEST}${NC}"
echo -e "Image Size:        ${YELLOW}${IMAGE_SIZE_MB} MB${NC}"
echo -e "Region:            ${YELLOW}${AWS_REGION}${NC}"
echo ""

# Step 8: Cleanup local images (optional)
read -p "Clean up local Docker images? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "\n${BLUE}Cleaning up local images...${NC}"
    docker rmi "${REPOSITORY_NAME}:${IMAGE_TAG}" || true
    docker rmi "${IMAGE_URI}" || true
    echo -e "${GREEN}✓ Cleanup complete${NC}"
fi

echo -e "\n${GREEN}🎉 All done!${NC}"
echo ""
echo -e "Next steps:"
echo -e "1. Update Lambda function with new image:"
echo -e "   ${BLUE}aws lambda update-function-code --function-name session-aggregator --image-uri ${IMAGE_URI}${NC}"
echo -e ""
echo -e "2. Or deploy using Terraform:"
echo -e "   ${BLUE}cd infrastructure/terraform && terraform apply${NC}"
echo ""
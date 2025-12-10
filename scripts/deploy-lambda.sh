#!/bin/bash
# Deploy or Update Lambda Function
# Usage: ./deploy-lambda.sh [create|update]

set -e

MODE=${1:-update}

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_status() { echo -e "${BLUE}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
print_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Configuration
FUNCTION_NAME="wistia-transformation"
ROLE_NAME="wistia-lambda-transformation-role"
RAW_BUCKET="wistia-raw"
TRANSFORMED_BUCKET="wistia-transformed"
AWS_REGION="${AWS_REGION:-us-east-1}"

echo "=================================="
echo "Deploying Lambda Function"
echo "=================================="
echo "Mode: $MODE"
echo "Function: $FUNCTION_NAME"
echo "Region: $AWS_REGION"
echo "=================================="
echo ""

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    print_error "AWS CLI is not installed"
    exit 1
fi

# Get AWS Account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
print_status "AWS Account ID: $ACCOUNT_ID"

# Package Lambda function
print_status "Packaging Lambda function..."
rm -rf lambda-package
rm -f lambda-function.zip

mkdir -p lambda-package
cp lambda/lambda_transformation.py lambda-package/
cp -r src lambda-package/

cd lambda-package
zip -r9 -q ../lambda-function.zip .
cd ..

ZIP_SIZE=$(du -h lambda-function.zip | cut -f1)
print_success "Function packaged: lambda-function.zip ($ZIP_SIZE)"

# Get layer ARN
print_status "Getting latest layer version..."
LAYER_ARN=$(aws lambda list-layer-versions \
    --layer-name wistia-pyspark-layer \
    --region $AWS_REGION \
    --query 'LayerVersions[0].LayerVersionArn' \
    --output text 2>/dev/null || echo "")

if [ -z "$LAYER_ARN" ] || [ "$LAYER_ARN" == "None" ]; then
    print_warning "Layer not found. Build and upload layer first:"
    print_warning "  ./build-lambda-layer.sh"
    print_warning "  aws lambda publish-layer-version --layer-name wistia-pyspark-layer --zip-file fileb://pyspark-layer.zip"
    exit 1
fi

print_status "Layer ARN: $LAYER_ARN"

# Create or Update function
if [ "$MODE" == "create" ]; then
    print_status "Creating Lambda function..."

    aws lambda create-function \
        --function-name $FUNCTION_NAME \
        --runtime python3.9 \
        --role arn:aws:iam::${ACCOUNT_ID}:role/$ROLE_NAME \
        --handler lambda_transformation.lambda_handler \
        --zip-file fileb://lambda-function.zip \
        --timeout 900 \
        --memory-size 3008 \
        --environment Variables="{
            AWS_BUCKET_NAME_RAW=$RAW_BUCKET,
            AWS_BUCKET_NAME_TRANSFORMED=$TRANSFORMED_BUCKET,
            AWS_REGION=$AWS_REGION
        }" \
        --layers $LAYER_ARN \
        --region $AWS_REGION

    print_success "Lambda function created!"

else
    print_status "Updating Lambda function code..."

    aws lambda update-function-code \
        --function-name $FUNCTION_NAME \
        --zip-file fileb://lambda-function.zip \
        --region $AWS_REGION

    print_status "Waiting for function to be updated..."
    aws lambda wait function-updated \
        --function-name $FUNCTION_NAME \
        --region $AWS_REGION

    print_status "Updating Lambda function configuration..."

    aws lambda update-function-configuration \
        --function-name $FUNCTION_NAME \
        --timeout 900 \
        --memory-size 3008 \
        --environment Variables="{
            AWS_BUCKET_NAME_RAW=$RAW_BUCKET,
            AWS_BUCKET_NAME_TRANSFORMED=$TRANSFORMED_BUCKET,
            AWS_REGION=$AWS_REGION
        }" \
        --layers $LAYER_ARN \
        --region $AWS_REGION

    print_success "Lambda function updated!"
fi

# Test invocation
echo ""
read -p "Do you want to test the function now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Invoking Lambda function..."

    aws lambda invoke \
        --function-name $FUNCTION_NAME \
        --payload '{}' \
        --region $AWS_REGION \
        response.json

    print_success "Function invoked successfully!"
    print_status "Response:"
    cat response.json | jq '.' || cat response.json

    print_status "Check CloudWatch logs:"
    echo "  aws logs tail /aws/lambda/$FUNCTION_NAME --follow"
fi

# Clean up
rm -f response.json

echo ""
print_success "Deployment complete!"
echo "=================================="
echo "Function Name: $FUNCTION_NAME"
echo "Region: $AWS_REGION"
echo "ARN: arn:aws:lambda:$AWS_REGION:$ACCOUNT_ID:function:$FUNCTION_NAME"
echo "=================================="

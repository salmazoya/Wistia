#!/bin/bash
# Build Lambda Layer for PySpark + Dependencies
# Usage: ./build-lambda-layer.sh

set -e

echo "=================================="
echo "Building Lambda Layer for PySpark"
echo "=================================="
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

print_status "Docker found: $(docker --version)"

# Clean up previous builds
print_status "Cleaning up previous builds..."
rm -rf lambda-layer
rm -f pyspark-layer.zip

# Create layer directory
print_status "Creating layer directory structure..."
mkdir -p lambda-layer/python

# Install dependencies using Docker (ensures Linux compatibility for Lambda)
print_status "Installing dependencies using Docker..."
print_status "This may take 5-10 minutes for PySpark..."

docker run --rm \
    -v $(pwd):/workspace \
    -w /workspace \
    public.ecr.aws/lambda/python:3.9 \
    pip install -r lambda/requirements-lambda.txt -t lambda-layer/python --no-cache-dir

if [ $? -ne 0 ]; then
    print_error "Failed to install dependencies"
    exit 1
fi

# Download Hadoop AWS JARs for S3 support
print_status "Downloading Hadoop AWS JARs for S3 support..."
JARS_DIR="lambda-layer/python/pyspark/jars"
mkdir -p $JARS_DIR

# Hadoop AWS JARs (required for s3a://)
HADOOP_VERSION="3.3.2"
AWS_SDK_VERSION="1.11.1026"

curl -L -o $JARS_DIR/hadoop-aws-$HADOOP_VERSION.jar \
    https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/$HADOOP_VERSION/hadoop-aws-$HADOOP_VERSION.jar

curl -L -o $JARS_DIR/aws-java-sdk-bundle-$AWS_SDK_VERSION.jar \
    https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/$AWS_SDK_VERSION/aws-java-sdk-bundle-$AWS_SDK_VERSION.jar

# Check layer size
print_status "Checking layer size..."
LAYER_SIZE=$(du -sh lambda-layer | cut -f1)
print_status "Layer size: $LAYER_SIZE"

# Package layer
print_status "Packaging layer..."
cd lambda-layer
zip -r9 -q ../pyspark-layer.zip .
cd ..

ZIP_SIZE=$(du -h pyspark-layer.zip | cut -f1)
print_success "Lambda layer built successfully!"
print_success "File: pyspark-layer.zip ($ZIP_SIZE)"

# Check if size is within Lambda limits
UNZIPPED_SIZE=$(unzip -l pyspark-layer.zip | tail -1 | awk '{print $1}')
LIMIT=$((250 * 1024 * 1024))  # 250 MB in bytes

if [ $UNZIPPED_SIZE -gt $LIMIT ]; then
    print_warning "Layer size ($UNZIPPED_SIZE bytes) exceeds Lambda limit (250 MB unzipped)"
    print_warning "Consider reducing dependencies or using multiple layers"
else
    print_success "Layer size is within Lambda limits"
fi

# Print next steps
echo ""
echo "=================================="
echo "Next Steps:"
echo "=================================="
echo "1. Upload layer to AWS:"
echo "   aws lambda publish-layer-version \\"
echo "       --layer-name wistia-pyspark-layer \\"
echo "       --zip-file fileb://pyspark-layer.zip \\"
echo "       --compatible-runtimes python3.9"
echo ""
echo "2. Get layer ARN:"
echo "   aws lambda list-layer-versions --layer-name wistia-pyspark-layer"
echo ""
echo "3. Attach to Lambda function (see AWS_LAMBDA_SETUP.md)"
echo "=================================="

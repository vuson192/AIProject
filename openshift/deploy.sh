#!/bin/bash
# ─── Quick deploy script cho OpenShift ───────────────────────────────────────
# Usage: ./openshift/deploy.sh
# Yêu cầu: đã login OpenShift (oc login ...)

set -e

PROJECT="ai-project"
echo "🚀 Deploying to OpenShift project: ${PROJECT}"

# Tạo project nếu chưa có
oc new-project ${PROJECT} 2>/dev/null || oc project ${PROJECT}

# Apply configs
echo "📋 Applying ConfigMaps..."
oc apply -f openshift/configmap.yml

# Build configs + Image Streams
echo "🏗️  Creating BuildConfigs..."
oc apply -f openshift/buildconfig.yml

# Deploy infra (Ollama + Qdrant)
echo "🗄️  Deploying Ollama + Qdrant..."
oc apply -f openshift/ollama.yml
oc apply -f openshift/qdrant.yml

# Build images
echo "🐳 Building Python image..."
oc start-build ai-service-python --from-dir=./AIService_Python --follow -n ${PROJECT}

echo "🐳 Building Spring image..."
oc start-build orchestration-spring --from-dir=./Orchestration_Spring --follow -n ${PROJECT}

# Deploy apps
echo "📦 Deploying applications..."
oc apply -f openshift/ai-service-python.yml
oc apply -f openshift/orchestration-spring.yml
oc apply -f openshift/routes.yml

# Wait
echo "⏳ Waiting for rollouts..."
oc rollout status deployment/ollama -n ${PROJECT} --timeout=120s || true
oc rollout status deployment/qdrant -n ${PROJECT} --timeout=120s || true
oc rollout status deployment/ai-service-python -n ${PROJECT} --timeout=300s
oc rollout status deployment/orchestration-spring -n ${PROJECT} --timeout=300s

# Pull models
echo "📥 Pulling Ollama models..."
OLLAMA_POD=$(oc get pod -l app=ollama -n ${PROJECT} -o jsonpath='{.items[0].metadata.name}')
oc exec ${OLLAMA_POD} -n ${PROJECT} -- ollama pull qwen3:8b
oc exec ${OLLAMA_POD} -n ${PROJECT} -- ollama pull nomic-embed-text

# Show routes
echo ""
echo "✅ Deployment complete!"
echo "─────────────────────────────────────────"
echo "API Gateway:  https://$(oc get route ai-api -n ${PROJECT} -o jsonpath='{.spec.host}')"
echo "Python Docs:  https://$(oc get route ai-service-docs -n ${PROJECT} -o jsonpath='{.spec.host}')/docs"
echo "─────────────────────────────────────────"

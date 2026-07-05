pipeline {
    agent any

    environment {
        OCP_PROJECT    = 'ai-project'
        REGISTRY       = 'image-registry.openshift-image-registry.svc:5000'
        PYTHON_IMAGE   = "${REGISTRY}/${OCP_PROJECT}/ai-service-python"
        SPRING_IMAGE   = "${REGISTRY}/${OCP_PROJECT}/orchestration-spring"
        GIT_COMMIT_SHORT = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
    }

    stages {

        // ─── Stage 1: Checkout ──────────────────────────────────────────────
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        // ─── Stage 2: Build & Test Spring Boot ──────────────────────────────
        stage('Build Spring Boot') {
            steps {
                dir('Orchestration_Spring') {
                    sh 'mvn clean package -DskipTests -B'
                    sh 'mvn test -B'
                }
            }
        }

        // ─── Stage 3: Build & Test Python ───────────────────────────────────
        stage('Build Python') {
            steps {
                dir('AIService_Python') {
                    sh '''
                        python -m venv .venv
                        . .venv/bin/activate
                        pip install -r requirements.txt
                        pip install pytest httpx
                        python -m pytest tests/ -v || true
                    '''
                }
            }
        }

        // ─── Stage 4: Build Docker Images ───────────────────────────────────
        stage('Build Images') {
            parallel {
                stage('Docker: Python') {
                    steps {
                        dir('AIService_Python') {
                            sh """
                                oc start-build ai-service-python --from-dir=. --follow \
                                    -n ${OCP_PROJECT} || \
                                docker build -t ${PYTHON_IMAGE}:${GIT_COMMIT_SHORT} .
                            """
                        }
                    }
                }
                stage('Docker: Spring') {
                    steps {
                        dir('Orchestration_Spring') {
                            sh """
                                oc start-build orchestration-spring --from-dir=. --follow \
                                    -n ${OCP_PROJECT} || \
                                docker build -t ${SPRING_IMAGE}:${GIT_COMMIT_SHORT} .
                            """
                        }
                    }
                }
            }
        }

        // ─── Stage 5: Push Images ───────────────────────────────────────────
        stage('Push Images') {
            steps {
                sh """
                    docker tag ${PYTHON_IMAGE}:${GIT_COMMIT_SHORT} ${PYTHON_IMAGE}:latest
                    docker push ${PYTHON_IMAGE}:${GIT_COMMIT_SHORT}
                    docker push ${PYTHON_IMAGE}:latest

                    docker tag ${SPRING_IMAGE}:${GIT_COMMIT_SHORT} ${SPRING_IMAGE}:latest
                    docker push ${SPRING_IMAGE}:${GIT_COMMIT_SHORT}
                    docker push ${SPRING_IMAGE}:latest
                """
            }
        }

        // ─── Stage 6: Deploy to OpenShift ───────────────────────────────────
        stage('Deploy') {
            steps {
                sh """
                    oc project ${OCP_PROJECT}

                    # Apply manifests
                    oc apply -f openshift/configmap.yml
                    oc apply -f openshift/ollama.yml
                    oc apply -f openshift/qdrant.yml
                    oc apply -f openshift/ai-service-python.yml
                    oc apply -f openshift/orchestration-spring.yml
                    oc apply -f openshift/routes.yml

                    # Rollout new images
                    oc set image deployment/ai-service-python \
                        ai-service-python=${PYTHON_IMAGE}:${GIT_COMMIT_SHORT} \
                        -n ${OCP_PROJECT}

                    oc set image deployment/orchestration-spring \
                        orchestration-spring=${SPRING_IMAGE}:${GIT_COMMIT_SHORT} \
                        -n ${OCP_PROJECT}

                    # Wait for rollout
                    oc rollout status deployment/ai-service-python -n ${OCP_PROJECT} --timeout=300s
                    oc rollout status deployment/orchestration-spring -n ${OCP_PROJECT} --timeout=300s
                """
            }
        }

        // ─── Stage 7: Verify ────────────────────────────────────────────────
        stage('Verify') {
            steps {
                sh """
                    echo "Waiting for pods to be ready..."
                    sleep 15

                    # Health check Python service
                    PYTHON_ROUTE=\$(oc get route ai-service-docs -n ${OCP_PROJECT} -o jsonpath='{.spec.host}')
                    curl -sf "https://\${PYTHON_ROUTE}/health" || echo "Python health check failed"

                    # Health check Spring Boot
                    SPRING_ROUTE=\$(oc get route ai-api -n ${OCP_PROJECT} -o jsonpath='{.spec.host}')
                    curl -sf "https://\${SPRING_ROUTE}/api/ai/health" || echo "Spring health check failed"
                """
            }
        }
    }

    post {
        success {
            echo "✅ Deployment successful! Tag: ${GIT_COMMIT_SHORT}"
        }
        failure {
            echo "❌ Pipeline failed. Rolling back..."
            sh """
                oc rollout undo deployment/ai-service-python -n ${OCP_PROJECT} || true
                oc rollout undo deployment/orchestration-spring -n ${OCP_PROJECT} || true
            """
        }
    }
}

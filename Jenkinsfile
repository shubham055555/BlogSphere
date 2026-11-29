pipeline {
    agent any

    triggers {
        pollSCM('H/2 * * * *')
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout()
        buildDiscarder(logRotator(numToKeepStr: '5'))
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build') {
            steps {
                sh 'docker build -t blogsphere:ci-${BUILD_NUMBER} backend'
            }
        }

        stage('Test and Coverage') {
            steps {
                sh '''
                    set -eu

                    rm -f coverage.xml

                    CID=$(docker create -e COVERAGE_FILE=/tmp/.coverage \
                      blogsphere:ci-${BUILD_NUMBER} \
                      pytest -q -p no:cacheprovider \
                      --cov=app \
                      --cov-report=term-missing \
                      --cov-report=xml:/tmp/coverage.xml)

                    trap 'docker rm -f "$CID" >/dev/null 2>&1 || true' EXIT

                    docker start -a "$CID"

                    EXIT_CODE=$(docker inspect \
                      --format='{{.State.ExitCode}}' "$CID")

                    test "$EXIT_CODE" -eq 0

                    docker cp "$CID":/tmp/coverage.xml coverage.xml

                    python3 - <<'PY'
import os
import xml.etree.ElementTree as ET

tree = ET.parse("coverage.xml")

for source in tree.findall("./sources/source"):
    source.text = os.path.abspath("backend")

tree.write("coverage.xml", encoding="utf-8", xml_declaration=True)
PY

                    test -s coverage.xml
                '''

                archiveArtifacts artifacts: 'coverage.xml',
                                 fingerprint: true
            }
        }

        stage('SonarQube Analysis and Quality Gate') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv('BlogSphere-SonarQube') {
                        sh """
                            "${scannerHome}/bin/sonar-scanner"
                        """
                    }
                }
            }
        }

        stage('Package') {
            steps {
                sh 'docker save blogsphere:ci-${BUILD_NUMBER} -o blogsphere.tar'

                archiveArtifacts artifacts: 'blogsphere.tar',
                                 fingerprint: true
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    set -eu

                    docker inspect blogsphere2-db-1 > /dev/null

                    docker tag blogsphere:ci-${BUILD_NUMBER} blogsphere2-web:latest

                    docker compose \
                      --env-file /var/jenkins_home/deploy/blogsphere.env \
                      -p blogsphere2 \
                      -f compose.yml \
                      up -d --no-deps --no-build --wait --wait-timeout 120 web
                '''
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                    docker exec blogsphere2-web-1 python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:5000/health').read().decode())"

                    docker inspect --format='{{.State.Health.Status}}' blogsphere2-db-1 | grep -x healthy

                    docker ps --filter name=blogsphere2
                '''
            }
        }
        stage('Promote Green via GitOps') {
            steps {
                withCredentials([
                    gitUsernamePassword(
                        credentialsId: 'github-gitops',
                        gitToolName: 'Default'
                    )
                ]) {
                    sh '''
                        set +x
                        set -eu
                        python3 scripts/promote_green.py
                    '''
                }
            }
        }
    }

    post {
        success {
            echo 'BlogSphere CI/CD deployment completed successfully!'
        }

        failure {
            echo 'Pipeline failed. Check tests, SonarQube Quality Gate and console output.'
        }

        always {
            echo 'Pipeline execution completed.'
        }
    }
}

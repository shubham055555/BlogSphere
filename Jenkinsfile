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

        stage('Test') {
            steps {
                sh 'docker run --rm blogsphere:ci-${BUILD_NUMBER} pytest -q -p no:cacheprovider'
            }
        }

        stage('Package') {
            steps {
                sh 'docker save blogsphere:ci-${BUILD_NUMBER} -o blogsphere.tar'
                archiveArtifacts artifacts: 'blogsphere.tar', fingerprint: true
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
    }

    post {
        success {
            echo 'BlogSphere CI/CD deployment completed successfully!'
        }

        failure {
            echo 'Pipeline failed. Check Jenkins console output.'
        }

        always {
            echo 'Pipeline execution completed.'
        }
    }
}

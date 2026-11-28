pipeline {
    agent any

    triggers {
        pollSCM('H/2 * * * *')
    }

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout') {
            steps {
                echo 'Checking out BlogSphere source code'
                checkout scm
            }
        }

        stage('Build') {
            steps {
                echo 'Building BlogSphere Docker image'
                sh 'docker build -t blogsphere:ci-${BUILD_NUMBER} backend'
            }
        }

        stage('Test') {
            steps {
                echo 'Running automated tests'
                sh 'docker run --rm blogsphere:ci-${BUILD_NUMBER} pytest -q -p no:cacheprovider'
            }
        }

        stage('Package') {
            steps {
                echo 'Packaging Docker image'
                sh 'docker save blogsphere:ci-${BUILD_NUMBER} -o blogsphere.tar'
                archiveArtifacts artifacts: 'blogsphere.tar', fingerprint: true
            }
        }
    }

    post {
        success {
            echo 'BlogSphere CI pipeline completed successfully!'
        }

        failure {
            echo 'Pipeline failed. Check console output.'
        }

        always {
            echo 'Pipeline execution completed.'
        }
    }
}

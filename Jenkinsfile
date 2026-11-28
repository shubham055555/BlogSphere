pipeline {
 agent any
 triggers { pollSCM('H/2 * * * *') }
 stages {
  stage('Build') { steps { sh 'docker build -t blogsphere:local backend' } }
  stage('Test') { steps { sh 'docker run --rm blogsphere:local pytest -q -p no:cacheprovider' } }
  stage('Package') { steps { sh 'docker save blogsphere:local -o blogsphere.tar'; archiveArtifacts artifacts: 'blogsphere.tar' } }
  stage('Deploy') { steps { sh 'docker compose up -d --build --wait' } }
 }
}

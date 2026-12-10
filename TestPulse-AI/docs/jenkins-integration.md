# Connect TestPulse to private Jenkins

TestPulse connects to one Jenkins job configured by the server process. It uses Jenkins' HTTPS JSON API with a Jenkins username and API token, reads the latest build and JUnit test report, and can queue the configured job after the build-trigger flag is enabled. Jenkins keeps responsibility for checking out and running the Java/Maven project.

## Configure a test-only Jenkins job first

The public repository Vaibh-git/MyProjects contains several separate Maven/Selenium projects rather than one root Maven build. Choose one subproject and configure a Jenkins job that checks out this repository and runs only that project's intended tests. The repository also contains Jenkins pipeline files whose checkout points to a different repository and whose stages include Docker publishing and Ansible deployment. Do not configure TestPulse to trigger those jobs.

The Jenkins job needs to publish JUnit XML through the Jenkins JUnit plugin. For a Maven job, a pipeline can publish Surefire and Failsafe output with this post stage:

    post {
      always {
        junit testResults: '**/target/surefire-reports/*.xml, **/target/failsafe-reports/*.xml'
      }
    }

Check the project's Java version, browser/driver setup, and Maven path before choosing the Jenkins agent. This repository has Selenium projects and at least one Windows-specific pipeline.

## Configure the local TestPulse process

Create a Jenkins API token for a dedicated least-privilege account that can read the chosen job and, only if needed, build it. Keep these values in the environment of the machine that runs TestPulse. Do not paste the token into the dashboard or commit it to a file.

    export TESTPULSE_JENKINS_URL="https://jenkins.example.com"
    export TESTPULSE_JENKINS_JOB="folder/test-only-job"
    export TESTPULSE_JENKINS_USER="testpulse-readonly"
    export TESTPULSE_JENKINS_API_TOKEN="your-jenkins-api-token"
    # Set this only after confirming the configured job cannot deploy or publish releases:
    export TESTPULSE_JENKINS_ALLOW_BUILD_TRIGGER="true"
    .venv/bin/python -m app dashboard

TESTPULSE_JENKINS_URL can include a Jenkins context path such as https://ci.example.com/jenkins. TESTPULSE_JENKINS_JOB is a Jenkins job name or slash-separated folder/job path. HTTPS is required. If a private CA is used, configure the machine's standard Python TLS trust store; TestPulse does not disable certificate checks.

The dashboard's Run button remains disabled unless TESTPULSE_JENKINS_ALLOW_BUILD_TRIGGER=true. When enabled, it queues the configured job; use Refresh status to read the latest result. The token is only sent server-to-server to the configured Jenkins origin. TestPulse rejects Jenkins links and redirects to another origin.

Run TestPulse on a machine that can reach the private Jenkins server, such as your development machine while connected to the company VPN or a trusted internal host. Do not expose this local dashboard publicly. The hosted sample preview is read-only and does not connect to Jenkins.

## Current scope

- One preconfigured Jenkins job per TestPulse server process.
- Reads the latest Jenkins build result and up to 300 cases from the published JUnit report.
- Manually queues builds; it does not install a Jenkins webhook or automatically rerun a PR.
- Maven/Selenium builds still run on Jenkins; TestPulse does not copy your Java repository or execute its code locally.
- Private repository checkout credentials remain configured in Jenkins.

## Jenkins pipeline for TestPulse-AI in MyProjects

Create a Pipeline job using the repository URL https://github.com/Vaibh-git/MyProjects.git, select the branch codex/add-testpulse-ai, and set the Script Path to TestPulse-AI/Jenkinsfile. The pipeline checks out the monorepo, runs the TestPulse Python/Playwright tests from this folder, and publishes reports/junit.xml through the JUnit plugin. It does not run the unrelated Maven projects or their Docker/Ansible deployment pipelines.

The Jenkins agent needs Python 3.11 or newer, network access to install the project requirements and Chromium, and Playwright's browser runtime dependencies. On Windows, the agent must have Python on PATH. For Linux, provision the required Chromium system libraries on the agent before running this job.

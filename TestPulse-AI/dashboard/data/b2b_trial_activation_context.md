# Demo application context

- A local fictional web app called Launchpad is used for the video demo.
- Test framework: Python, pytest, Playwright sync API.
- The app URL is provided by the `saas_demo_url` pytest fixture.
- Workspace fields use accessible labels `Workspace name` and `Work email`.
- The primary button is `Create workspace`.
- The project form appears after creating a workspace, with label `Project name` and button `Create project`.
- The invite form has label `Teammate email`, a role selector labelled `Role`, and button `Send invite`.
- The supported roles in this fictional demo are `Member` and `Admin`.
- The onboarding checklist shows workspace, project, and invite progress. Inviting a teammate is optional.
- A test email must be synthetic; there is no real email delivery.

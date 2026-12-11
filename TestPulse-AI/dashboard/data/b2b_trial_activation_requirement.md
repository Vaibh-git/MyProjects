# Requirement: activate a B2B SaaS workspace

## User story

As a new customer evaluating the product, I want to create a workspace, set up my first project, and invite a teammate so that my team can experience value during the trial.

## Acceptance criteria

1. A user can create a workspace by entering a workspace name and work email.
2. A workspace name is required. If it is missing, the workspace is not created and the user sees a clear validation message.
3. After workspace creation, the user can create a project. The project appears in the workspace and the setup checklist advances.
4. A user can invite a teammate by email and choose a role. The invitation is shown as pending and the setup checklist advances.
5. An invalid teammate email is rejected with a clear message, and no invitation is created.
6. The user can finish onboarding without inviting a teammate; the invite is encouraged but optional.

## Out of scope

- Real email delivery, billing, authentication, and data persistence.
- Trial expiration and plan upgrade.
- Exact copy, workspace-name constraints, allowed email domains, and role permissions beyond the stated role choice.

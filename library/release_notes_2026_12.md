# Release 2026.12 (SAMPLE, fictional)
Owner: Product Enablement | Version: 1.1 | Last reviewed: 2026-12-02
Released: 2026-12-02

## Feature: Automated Risk Flags
### What changed
- Projects now show an automatic risk flag when a milestone slips by more than 5 days or a task has no owner.
- Flags appear on the project dashboard and in the weekly summary email.
### What to demo
- Open a project with a late milestone and show the flag appearing.
- Resolve the cause and show the flag clearing within one hour.
### What to watch out for
- Tasks assigned to roles with no mapped user count as "no owner" and trigger flags.
- Flags use planned dates, so projects with outdated plans will raise noisy flags.
### What to update in delivery
- Add "map roles to users" to the kickoff checklist before go-live.
- Review the plan dates with the customer before turning flags on.
- Tell customers that a flag is a prompt for a conversation, not a status verdict.

## Feature: Bulk Task Reassignment
### What changed
- Admins can move many tasks from one owner to another in a single action.
### What to demo
- Select 20 tasks owned by one consultant and reassign them to a colleague.
### What to watch out for
- Each new owner gets a notification per task unless quiet mode is on.
- Only admins can reassign. Project owners without admin rights cannot.
### What to update in delivery
- Use it for consultant handovers and tell the customer before reassigning their tasks.

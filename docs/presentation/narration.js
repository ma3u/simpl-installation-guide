window.NARRATION = [
  {
    "id": "01-title",
    "text": "This is our Simpl hackathon day in six minutes. We started with an installation guide. We ended with a complete data space on three platforms: my MacBook, the German sovereign cloud STACKIT, and OVH at the hackathon."
  },
  {
    "id": "02-task",
    "text": "The task of the day is easy to say: install Simpl-Open 4.1 and test its installation guide. That means four agents: the Common Components, the Governance Authority, a Data Provider and a Consumer. Then onboard both participants, prove the trust between them, and exchange data from end to end."
  },
  {
    "id": "03-challenges",
    "text": "Four challenges shaped the day. First, there is no end-to-end installation guide. The official guide links about forty component READMEs, with two parallel installation paths and no acceptance test at the end. Second, the guide hides requirements. We collected eighty findings at the desk and fifty-two more during the real installation, from storage classes to undocumented passwords. Third, memory. The images are built for Intel processors only, and on a MacBook with 32 gigabytes the full stack does not fit without tuning. Fourth, data exchange did not work out of the box. The signing identity was only a placeholder, and the catalogue rejected every offering."
  },
  {
    "id": "04-local-install",
    "text": "Our first achievement, for every developer: the local installation is solved. The missing end-to-end guide now exists: one single path of twelve steps, from an empty laptop to onboarded participants. Thirty-four numbered scripts repeat the installation, fixes included. One command runs all 335 tests, in two phases, so a small laptop manages them too. And the stack got lighter on any laptop: Keycloak starts in under five seconds instead of forty-six, Kafka needs a third of its memory, and the pods reserve half of the memory instead of nearly all of it. Two merge requests are prepared for the Simpl team."
  },
  {
    "id": "05-macbook",
    "text": "Second, on the Mac: it runs on a MacBook. All four agents live in one Kubernetes cluster on OrbStack, with 28 gigabytes of the MacBook's 32. The Simpl images are built for Intel only, so on Apple silicon they ran in emulation. We rebuilt all Simpl Java services natively, and the certificate authority too: a quarter less memory per service, Java starts twice as fast, the certificate authority is ready in one minute instead of two and a half, and the data exchange takes 40 percent less time, with three times as much memory free. Here you see the live system: Argo CD, both onboarding requests approved, and the Provider's echo page, connected and secured with mutual TLS. On the MacBook, all 335 tests pass, data exchange included."
  },
  {
    "id": "06-roles",
    "text": "The portal shows each user only what their role allows. The tier-2 manager checks the connection with echo and ping. The notary approves the onboarding requests. The attribute manager maintains the identity attributes. At the Provider, the onboarder installs the credential, and the users and roles manager synchronises the attributes. Without the right role, the portal answers: role restricted access."
  },
  {
    "id": "07-stackit",
    "text": "Third: the same manifests run on STACKIT. From an empty project to onboarded participants in fifty-three minutes. One hundred and eleven pods, thirty-two public endpoints with trusted certificates, and mutual TLS between the Authority, the Provider and the Consumer. That makes Simpl-Open multi-cloud, on three platforms: the MacBook, STACKIT and, at the hackathon, OVH."
  },
  {
    "id": "08-tests",
    "text": "Fourth: we test everything. Our Bruno collection has twelve folders, from logins and onboarding to the full data exchange: publish an offering, find it, agree on a contract, and transfer the data. On STACKIT, all 279 tests passed. Since then, the collection has grown to 335 tests, and today the MacBook passes all of them, in two phases."
  },
  {
    "id": "09-outlook",
    "text": "What comes next? Four suggestions. Update to EDC 1.0 with the Connector Fabric Manager. Fix the vulnerabilities: the scan found 387 critical findings, and 87 percent of all findings already have a fix. A second scan of the orchestration platform, with Dagster, Superset and Gitea, found 320 more, and components that are years out of date. Implement use cases with real data, where the data plane runs at the data source. And the European Health Data Space is the perfect use case: sensitive data stays where it is, and is shared only under a contract."
  },
  {
    "id": "10-simpl-live",
    "text": "Who installs Simpl-Open next? The data spaces of Simpl-Live. In wave one, six data spaces finished their feasibility studies in 2024, among them the European Health Data Space. Since 2026 they are in the implementation phase. In wave two, five more initiatives, from energy and agriculture to mobility, studied the integration in 2025. Their implementations come next. Each of them starts where we started today: install, onboard, trust, exchange and test."
  },
  {
    "id": "11-close",
    "text": "One day, three platforms, one working data space. Our conclusion: AI accelerates the installation and raises the quality of data space participants. Simpl-Open runs. Now let us put real data on it. One question remains: how do we contribute these results as a Simpl community contribution? Through the Simpl-Open Community Fork on code.europa.eu: sign in with EU Login, request access, and open merge requests against the upstream develop branch. The contribution plan is linked on this slide. Next comes a fully automated SDLC: pre-commit hooks and CI/CD pipelines to the MacBook, STACKIT and OVH, so every change arrives tested and gets an answer within three days. The guide, the scripts and the tests are public: scan the code. Thank you."
  }
];

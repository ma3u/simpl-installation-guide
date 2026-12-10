window.NARRATION = [
  {
    "id": "01-title",
    "text": "This is our Simpl hackathon day. At the hackathon, our Group 1 installed the official Simpl-Open 4.0 on OVH. Before that, we installed version 4.1 on Matthias's MacBook and on the German sovereign cloud STACKIT. One data space, on three platforms.",
    "speaker": "Mitchell"
  },
  {
    "id": "02-task",
    "text": "The task of the day is easy to say: install Simpl-Open and test its installation guide: the official version 4.0 on OVH at the hackathon, and before that version 4.1 on Matthias's MacBook and STACKIT. That means four agents: the Common Components, the Governance Authority, a Data Provider and a Consumer. Then onboard both participants, prove the trust between them, and exchange data from end to end.",
    "speaker": "Mitchell"
  },
  {
    "id": "03-ovh",
    "text": "At the hackathon, our Group 1 installed Simpl-Open 4.0 on OVH, with the official Ansible runbook. All fourteen stages passed in three and a half hours, seven of them with documented deviations. The Authority onboarded our Consumer and our Data Provider, and the Echo check shows them connected and secured. Late in the day, the full data exchange worked too: publish, find, contract and transfer, after two workarounds. We gave the issuer a test signing identity, and the Provider rights on the Consumer's bucket. The two worst blockers came from the platform, not from Simpl: the cluster could not download from Elastic, and a platform update broke the ingress controller. We logged forty-three findings, filed them as twenty-four issues on GitLab, and prepared four fixes.",
    "speaker": "Mitchell"
  },
  {
    "id": "04-roles",
    "text": "On OVH too, the portal shows each user only what their role allows. The tier-2 manager created the onboarding templates. Each applicant registered and submitted its request. The notary reviewed and approved both requests. At each participant, the onboarder created the keypair, installed the credential and checked the echo. Without the right role, the portal answers: role restricted access.",
    "speaker": "Mitchell"
  },
  {
    "id": "05-ovh-beyond",
    "text": "Beyond the runbook, we tested and watched the platform. Our Bruno end-to-end tests run inside the cluster: eighty-five of eighty-seven requests pass, the data exchange included. Four Kibana dashboards show who accessed which data, with traffic lights. Six alert rules look for breaches, and password guessing and a request spike fired for real during our load tests. Under load, we found Simpl's limits. With sixteen virtual users, the data exchange included, the platform served thirty-seven requests per second, and response times stayed good. With forty users, the Authority's authentication provider and PostgreSQL ran at eighty-seven percent of their CPU limits. And the tier-2 proxy ran out of memory: it creates a new HTTP client for every call and never closes it, so its threads pile up until the pod is killed. That is a real bug, every long-running participant will hit it, and we filed it.",
    "speaker": "Francisco"
  },
  {
    "id": "06-contributions",
    "text": "We gave our findings back to the Simpl team. Group 1 filed twenty-four issues on code.europa.eu, four of them confidential security reports. Four fixes are ready as patches, because our account could not open merge requests, and four more issues are already fixed in newer chart versions that 4.0 does not use yet. Thirteen pull requests in the public mirror of our guide hold the findings, the patches, the tests, the dashboards, the contribution plan and this presentation.",
    "speaker": "Francisco"
  },
  {
    "id": "07-goals",
    "text": "Before the hackathon, we installed version 4.1 on my MacBook and on STACKIT, with two goals. First, a better developer experience on the Mac: the whole data space on one MacBook, with a quarter less memory than upstream, a restart in six and a half minutes, and all 335 tests in about one minute. Second, a German cloud provider next to OVH: the same manifests run on STACKIT, the sovereign cloud, from an empty project to onboarded participants in fifty-three minutes.",
    "speaker": "Matthias"
  },
  {
    "id": "08-challenges",
    "text": "Four challenges shaped that work. First, there is no end-to-end installation guide. The official guide links about forty component READMEs, with two parallel installation paths and no acceptance test at the end. Second, the guide hides requirements. We collected eighty findings at the desk and fifty-two more during the real installation, from storage classes to undocumented passwords. Third, memory. The images are built for Intel processors only, and on a MacBook with 32 gigabytes the full stack does not fit without tuning. Fourth, data exchange did not work out of the box. The signing identity was only a placeholder, and the catalogue rejected every offering.",
    "speaker": "Matthias"
  },
  {
    "id": "09-local-install",
    "text": "Our first achievement, for every developer: the local installation is solved. The missing end-to-end guide now exists: one single path of twelve steps, from an empty laptop to onboarded participants. Thirty-four numbered scripts repeat the installation, fixes included. One command runs all 335 tests, in two phases, so a laptop manages them too. And the stack got lighter and faster on any laptop: Keycloak starts in under five seconds instead of forty-six, OpenBao is unsealed in 25 seconds instead of up to four minutes, the certificate authority no longer boots twice, Kafka needs a third of its memory, and the pods reserve half of the memory instead of nearly all of it. Two merge requests are prepared for the Simpl team.",
    "speaker": "Matthias"
  },
  {
    "id": "10-macbook",
    "text": "Second, on the Mac: it runs on a MacBook. All four agents live in one Kubernetes cluster on OrbStack, with 28 gigabytes of the MacBook's 32. The Simpl images are built for Intel only, so on Apple silicon they ran in emulation. We rebuilt all Simpl Java services natively, and the certificate authority too. Compared with the upstream install, each Java service needs over a third less memory, and after a restart all pods are ready in six and a half minutes. Here you see the live system: Argo CD, both onboarding requests approved, and the Provider's echo page, connected and secured with mutual TLS. On the MacBook, all 335 tests pass, data exchange included, and all 17 frontends load.",
    "speaker": "Matthias"
  },
  {
    "id": "11-components",
    "text": "Why did we build this page? The local lab has thirty endpoints, fifteen different logins, and ten passwords and tokens that change with every deployment. And from its name alone, you rarely know what a component is for. So we put all of it on one screen: every box says what it is for, and who logs in. After each deployment the page reads the passwords from the cluster, and one click opens any component, already logged in.",
    "speaker": "Matthias"
  },
  {
    "id": "12-stackit",
    "text": "Third: the same manifests run on STACKIT. From an empty project to onboarded participants in fifty-three minutes. One hundred and eleven pods, thirty-two public endpoints with trusted certificates, and mutual TLS between the Authority, the Provider and the Consumer. That makes Simpl-Open multi-cloud, on three platforms: the MacBook, STACKIT and, at the hackathon, OVH.",
    "speaker": "Matthias"
  },
  {
    "id": "13-tests",
    "text": "Fourth: we test everything. Our Bruno collection has twelve folders, from logins and onboarding to the full data exchange: publish an offering, find it, agree on a contract, and transfer the data. On STACKIT, all 279 tests passed. Since then, the collection has grown to 335 tests, and today the MacBook passes all of them, in two phases. At the hackathon, Group 1 ran the 4.0 collection on OVH: 180 of 184 tests pass, the data exchange included.",
    "speaker": "Matthias"
  },
  {
    "id": "14-outlook",
    "text": "What comes next? Five suggestions. Update to EDC 1.0 with the Connector Fabric Manager. Fix the vulnerabilities: the scan of all 81 images, with Dagster, Superset and Gitea, found 700 critical findings. 69 percent of all findings already have a fix, and some components are years out of date. Go post-quantum, now: on 2 December the NSA urged an immediate move, after AI labs found weaknesses in some of today's public-key cryptography. Every key in Simpl is classical. Java 25, tested in our lab, already makes the participant connections hybrid; the roadmap pulls the rest forward. Automate the SDLC: pre-commit hooks and CI/CD pipelines to the MacBook, STACKIT and OVH, so every change arrives tested and gets an answer within three days. And use cases with real data, with the European Health Data Space first: the data plane runs at the data source, so sensitive data stays with its holder and is shared only under a contract.",
    "speaker": "Matthias"
  },
  {
    "id": "15-simpl-live",
    "text": "Who installs Simpl-Open next? The data spaces of Simpl-Live. In wave one, six data spaces finished their feasibility studies in 2024, among them the European Health Data Space. Since 2026 they are in the implementation phase. In wave two, five more initiatives, from energy and agriculture to mobility, studied the integration in 2025. Their implementations come next. Each of them starts where we started today: install, onboard, trust, exchange and test.",
    "speaker": "Matthias"
  },
  {
    "id": "16-close",
    "text": "One day, three platforms, one working data space. Our conclusion: AI accelerates the installation and raises the quality of data space participants. Simpl-Open runs. Now let us put real data on it. One question remains: how do we contribute these results as a Simpl community contribution? Through the Simpl-Open Community Fork on code.europa.eu: sign in with EU Login, request access, and open merge requests against the upstream develop branch. The contribution plan is linked on this slide. The guide, the scripts and the tests are public: scan the code.",
    "speaker": "Matthias"
  },
  {
    "id": "17-group1",
    "text": "This was Group 1 at the Simpl hackathon: Matthias Buchhorn-Roth, Cedric Fieux, Francisco Rey Garduño and Mitchell Vargas. Thank you.",
    "speaker": "Mitchell"
  }
];

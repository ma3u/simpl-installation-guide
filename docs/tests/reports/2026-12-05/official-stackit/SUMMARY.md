# Official IAA suite on STACKIT

Tags: `@trustComponents and @lvl_smoke and @non_destructive and @rbac and not @destructive`

**50/50 scenarios passed**

| Feature | Scenario | Result | First failing step |
|---|---|---|---|
| authenticationprovider/Participant-Tier-2-admin-retrieves-participant-renewal-config.feature | Participant Tier 2 administrator retrieves the participant's automatic renewal configuration without sufficient permissions | passed |  |
| authenticationprovider/Participant-Tier-2-admin-retrieves-participant-renewal-config.feature | Participant Tier 2 administrator retrieves the participant's automatic renewal configuration without authentication | passed |  |
| authenticationprovider/Participant-Tier-2-admin-sets-participant-renewal-config.feature | Participant Tier 2 administrator sets the participant's automatic renewal configuration without sufficient permissions | passed |  |
| authenticationprovider/Participant-Tier-2-admin-sets-participant-renewal-config.feature | Participant Tier 2 administrator sets the participant's automatic renewal configuration without authentication | passed |  |
| authenticationprovider/Participant-agent-synchronizes-identity-attributes.feature | Synchronize participant identity attributes with governance authority - unauthenticated | passed |  |
| authenticationprovider/Participant-agent-synchronizes-identity-attributes.feature | Synchronize participant identity attributes with governance authority - unauthorized | passed |  |
| authenticationprovider/Participant-installs-credential.feature | Participant installs a credential but user is unauthenticated | passed |  |
| authenticationprovider/Participant-installs-credential.feature | Participant installs a credential but user has wrong role | passed |  |
| authenticationprovider/Participant-installs-credential.feature | Participant provides a reason when uploading a credential - Reject insufficient role | passed |  |
| authenticationprovider/Participant-submits-csr.feature | Dataspace participant submits CSR to the Dataspace Governance Authority with invalid role | passed |  |
| authenticationprovider/Participant-submits-csr.feature | Dataspace participant submits CSR to the Dataspace Governance Authority with unauthenticated user | passed |  |
| authenticationprovider/activeKeypair.feature | Check for existence by a user with incorrect role | passed |  |
| authenticationprovider/activeKeypair.feature | Check for existence by an unauthenticated user | passed |  |
| authenticationprovider/currentKeypairEncryptionAlgorithm.feature | Dataspace participant retrieves current keypair encryption algorithm - Wrong role | passed |  |
| authenticationprovider/currentKeypairEncryptionAlgorithm.feature | Dataspace participant retrieves current keypair encryption algorithm - Unauthorized user | passed |  |
| authenticationprovider/keyPairManagement.feature | Unauthorized user | passed |  |
| authenticationprovider/keyPairManagement.feature | User with wrong role | passed |  |
| authenticationprovider/keyPairRenew.feature | Dataspace participant requests new credential issuance with invalid role | passed |  |
| authenticationprovider/keyPairRenew.feature | Dataspace participant requests new credential issuance with unauthenticated user | passed |  |
| identityprovider/Authority-submit-replace-csr.feature | Dataspace Governance Authority retrieves a participant certificate signing request for a participant with a user with the wrong role | passed |  |
| identityprovider/Authority-submit-replace-csr.feature | Dataspace Governance Authority retrieves a participant certificate signing request for a participant with a user with an unauthenticated user | passed |  |
| identityprovider/Create-credential.feature | Dataspace Governance Authority attempts to issue a credential to a participant with a user with wrong roles | passed |  |
| identityprovider/Create-credential.feature | Dataspace Governance Authority attempts to issue a credential to a participant with an unauthenticated user | passed |  |
| identityprovider/Retrieve-credentials-of-participant-by-identifier.feature | Retrieval of a credential by an user with the wrong role | passed |  |
| identityprovider/Retrieve-credentials-of-participant-by-identifier.feature | Retrieval of a credential by an unauthenticated user | passed |  |
| identityprovider/Retrieve-participant-csr.feature | Dataspace Governance Authority retrieves a participant certificate signing request for a participant with a user with the wrong role | passed |  |
| identityprovider/Retrieve-participant-csr.feature | Dataspace Governance Authority retrieves a participant certificate signing request for a participant with a user with an unauthenticated user | passed |  |
| identityprovider/Retrieve-participant-details.feature | Retrieval of a participant's details by an unauthenticated user | passed |  |
| identityprovider/Retrieve-participant-list.feature | Retrieval of participants by an user with the wrong role | passed |  |
| identityprovider/Retrieve-participant-list.feature | Retrieval of participants by an unauthenticated user | passed |  |
| identityprovider/Updates-the-status-of-a-credential.feature | Dataspace Governance Authority provides a reason when changing a credential status - PATCH /credentials/{credentialId} returns 401 for unauthenticated user | passed |  |
| identityprovider/Updates-the-status-of-a-credential.feature | Dataspace Governance Authority provides a reason when changing a credential status - PATCH /credentials/{credentialId} returns 403 for unauthorized role | passed |  |
| identityprovider/User-retrieves-default-renewal-config.feature | Dataspace Governance Authority unauthenticated user attempts to retrieve the default automatic renewal configuration | passed |  |
| identityprovider/User-retrieves-default-renewal-config.feature | Dataspace Governance Authority user retrieves the default automatic renewal configuration with invalid role | passed |  |
| onboarding/Retrieve-eIDAS-attributes.feature | Access denied when user without T2IAA_M role tries to retrieve eIDAS attributes | passed |  |
| onboarding/Retrieve-eIDAS-attributes.feature | Access denied when user is not authenticated | passed |  |
| onboarding/User-retrieves-basic-user-info-onboarding.feature | Unauthenticated user fails to retrieve user information | passed |  |
| usersroles/Create-New-Role.feature | Create role with an unauthenticated user | passed |  |
| usersroles/Get-Role-Request.feature | Successfully retrieve a role request - unauthenticated user | passed |  |
| usersroles/Participant-user-retrieves-user-of-the-participant-agent.feature | Search a user - 401 Unauthorized response | passed |  |
| usersroles/Participant-user-retrieves-user-of-the-participant-agent.feature | Search a user - 403 Forbidden response | passed |  |
| usersroles/Search-Role-Requests.feature | Search Role Requests - malformed request | passed |  |
| usersroles/Search-Role-Requests.feature | Search Role Requests - unauthenticated user | passed |  |
| usersroles/Search-Role-Requests.feature | Search Role Requests - unauthorized user | passed |  |
| usersroles/Search-Roles.feature | Search roles - bad request | passed |  |
| usersroles/Update-Role.feature | Update a role with an authenticated user | passed |  |
| usersroles/Update-Role.feature | Update a role with unauthorized role | passed |  |
| usersroles/Update-Roles-Identity-Attributes.feature | updates the list of identity attributes with an unauthenticated user | passed |  |
| usersroles/Update-Roles-Identity-Attributes.feature | updates the list of identity attributes with a user without T1UAR_M role | passed |  |
| usersroles/User-retrieves-basic-user-info.feature | Unauthenticated user fails to retrieve user information | passed |  |

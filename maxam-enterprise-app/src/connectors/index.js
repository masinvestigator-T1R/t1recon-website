'use strict';

/**
 * Read-only OAuth connector stubs for Gmail, Drive, Social.
 * Mock data mode for full UI demo. Never store secrets in the repo.
 */

const { finding } = require('../lib/status');
const { audit } = require('../lib/transparency');

const SETUP_STEPS = {
  gmail: [
    'Create a Google Cloud OAuth client (Desktop) in your own GCP project.',
    'Enable Gmail API read-only scopes: gmail.metadata, gmail.settings.basic (read).',
    'Place client id/secret in local env vars only — never commit them, never write to Keychain from this app.',
    'Authorize Maxam Enterprise; tokens stay in local app data only. Existing passwords and logins are never changed.',
    'Connectors only read forwarding rules, OAuth grants, and login challenge metadata (read-only).'
  ],
  drive: [
    'Enable Google Drive API with drive.metadata.readonly.',
    'Authorize read-only access; tokens local-only.',
    'Maxam lists public/external shares — it never changes permissions unless you act in Google UI.'
  ],
  social: [
    'Configure X / YouTube developer apps with read-only scopes.',
    'Authorize Maxam Enterprise; no posting or account changes.',
    'Reviews suspicious logins and lookalike handles only.'
  ]
};

function getMockConnectorFindings() {
  audit.log({
    action: 'connector_mock',
    module: 'connectors',
    reason: 'Using mock connector data for demonstration (no live OAuth tokens)',
    dataAccessed: { mode: 'mock' }
  });
  return {
    mode: 'mock',
    gmail: {
      forwardingRules: [{ to: 'unknown-forward@example.com', enabled: true }],
      oauthGrants: [{ app: 'Unknown Analytics', scope: 'gmail.readonly', new: true }],
      suspiciousLogins: [{ ip: '203.0.113.10', location: 'Unknown', at: new Date().toISOString() }]
    },
    drive: {
      publicShares: [{ name: 'Q4-plan.pdf', link: 'anyone with link', risk: 'high' }]
    },
    social: {
      impersonation: [{ platform: 'x', handle: '@t1recon_support', note: 'Lookalike' }]
    },
    findings: [
      finding('gmail_forwarding', 'threat', 'Unexpected forwarding rule detected (mock)', {
        checkId: 'CONN-GMAIL-FWD'
      }),
      finding('gmail_oauth_grant', 'warning', 'New or risky OAuth grant (mock)', { checkId: 'CONN-GMAIL-OAUTH' }),
      finding('drive_public_share', 'warning', 'Public Google Drive share detected (mock)', {
        checkId: 'CONN-DRIVE-PUB'
      }),
      finding('impersonation_account', 'threat', 'Possible impersonation account (mock)', {
        checkId: 'CONN-SOCIAL-IMP'
      })
    ]
  };
}

function connectorStatus(assets = {}) {
  return {
    setup: SETUP_STEPS,
    gmail: {
      connected: Boolean(assets.emailAccounts?.some((e) => e.oauthConnected)),
      mode: assets.mockMode ? 'mock' : 'live-stub'
    },
    drive: {
      connected: Boolean(assets.driveAccounts?.some((d) => d.oauthConnected)),
      mode: assets.mockMode ? 'mock' : 'live-stub'
    },
    social: {
      connected: Boolean(assets.socialAccounts?.some((s) => s.oauthConnected)),
      mode: assets.mockMode ? 'mock' : 'live-stub'
    },
    note: 'Stubs ship ready; connect OAuth locally. Secrets never belong in git.'
  };
}

module.exports = { SETUP_STEPS, getMockConnectorFindings, connectorStatus };

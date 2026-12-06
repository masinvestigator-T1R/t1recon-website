'use strict';

/**
 * Headless runner — malware/spyware first, then full check.
 * Usage: node src/cli.js [--mock] [--quick|--full|--selftest|--gate]
 */

const { runQuickProtectionScan, runFullCheck } = require('./services/engine');
const { runSelfTests, installLaunchAgent } = require('./sentinel/sentinel');
const { build360Gate } = require('./modules/gate360');

async function main() {
  const args = process.argv.slice(2);
  const mock = args.includes('--mock') || process.env.MAXAM_MOCK === '1';

  if (args.includes('--install-sentinel')) {
    console.log(JSON.stringify(installLaunchAgent(), null, 2));
    return;
  }
  if (args.includes('--selftest')) {
    console.log(JSON.stringify(await runSelfTests({ mock }), null, 2));
    return;
  }
  if (args.includes('--gate')) {
    console.log(JSON.stringify(await build360Gate({ mock }), null, 2));
    return;
  }
  if (args.includes('--full')) {
    console.log(JSON.stringify(await runFullCheck({ mock }), null, 2));
    return;
  }

  // default quick
  console.log(JSON.stringify(await runQuickProtectionScan({ mock }), null, 2));
}

main().catch((err) => {
  console.error(JSON.stringify({ ok: false, message: err.message }, null, 2));
  process.exitCode = 1;
});

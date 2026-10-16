// claude-studio patch for CloudCLI 1.37.4 (pinned): allow several workspace roots and whole drives.
// Upstream accepts one WORKSPACES_ROOT (default: home) and a drive root like C:\ never matches
// (it compares against "C:\\" + "\\"). With WORKSPACES_ROOTS="C:\;M:\" any folder on C: and M: can be a
// workspace; FORBIDDEN_WORKSPACE_PATHS (C:\Windows, Program Files...) still apply.
// Idempotent; run by local-ai/ia-locale.ps1 before the server starts. Exits 1 if the code changed.
import fs from 'fs';
import path from 'path';

const file = path.join(process.env.APPDATA, 'npm/node_modules/@cloudcli-ai/cloudcli/dist-server/server/shared/utils.js');
const MARK = '/* claude-studio patch: several roots */';
let src = fs.readFileSync(file, 'utf8');
if (src.includes(MARK)) process.exit(0);

const edits = [
  ['        const resolvedWorkspaceRoot = normalizeProjectPath(await realpath(WORKSPACES_ROOT));\n' +
   '        if (!resolvedPath.startsWith(`${resolvedWorkspaceRoot}${path.sep}`)\n' +
   '            && resolvedPath !== resolvedWorkspaceRoot) {',
   '        ' + MARK + '\n' +
   "        const resolvedWorkspaceRoots = await Promise.all((process.env.WORKSPACES_ROOTS || WORKSPACES_ROOT).split(';')\n" +
   '            .filter(Boolean).map(async (root) => normalizeProjectPath(await realpath(root))));\n' +
   '        const inWorkspaceRoot = (p) => resolvedWorkspaceRoots.some((root) => p === root\n' +
   '            || p.startsWith(root.endsWith(path.sep) ? root : `${root}${path.sep}`));\n' +
   '        if (!inWorkspaceRoot(resolvedPath)) {'],
  ['                if (!realSymlinkPath.startsWith(`${resolvedWorkspaceRoot}${path.sep}`)\n' +
   '                    && realSymlinkPath !== resolvedWorkspaceRoot) {',
   '                if (!inWorkspaceRoot(realSymlinkPath)) {'],
];
const eol = src.includes('\r\n') ? '\r\n' : '\n';
for (const [from, to] of edits) {
  const a = from.replace(/\n/g, eol);
  if (!src.includes(a)) {
    console.error('patch-cloudcli: code changed upstream, not patched (expected CloudCLI 1.37.4): ' + file);
    process.exit(1);
  }
  src = src.replace(a, to.replace(/\n/g, eol));
}
fs.writeFileSync(file, src);
console.log('patch-cloudcli: patched ' + file);

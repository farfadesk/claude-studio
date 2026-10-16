// claude-studio patch for CloudCLI 1.37.4 (pinned): workspaces on every drive.
// 1. utils.js: upstream accepts one WORKSPACES_ROOT (default: home) and a drive root like C:\ never matches
//    (it compares against "C:\\" + "\\"). With WORKSPACES_ROOTS="C:\;M:\" any folder on C: and M: can be a
//    workspace; FORBIDDEN_WORKSPACE_PATHS (C:\Windows, Program Files...) still apply.
// 2. file-tree.service.js: the folder browser can only go up, so at a drive root it also lists the other
//    roots (click C:\ -> M:\).
// Idempotent; run by local-ai/ia-locale.ps1 before the server starts. Exits 1 if the code changed upstream.
import fs from 'fs';
import path from 'path';

const base = path.join(process.env.APPDATA, 'npm/node_modules/@cloudcli-ai/cloudcli/dist-server/server');
const patches = [
  { file: 'shared/utils.js', mark: '/* claude-studio patch: several roots */', edits: [
    ['        const resolvedWorkspaceRoot = normalizeProjectPath(await realpath(WORKSPACES_ROOT));\n' +
     '        if (!resolvedPath.startsWith(`${resolvedWorkspaceRoot}${path.sep}`)\n' +
     '            && resolvedPath !== resolvedWorkspaceRoot) {',
     '        /* claude-studio patch: several roots */\n' +
     "        const resolvedWorkspaceRoots = await Promise.all((process.env.WORKSPACES_ROOTS || WORKSPACES_ROOT).split(';')\n" +
     '            .filter(Boolean).map(async (root) => normalizeProjectPath(await realpath(root))));\n' +
     '        const inWorkspaceRoot = (p) => resolvedWorkspaceRoots.some((root) => p === root\n' +
     '            || p.startsWith(root.endsWith(path.sep) ? root : `${root}${path.sep}`));\n' +
     '        if (!inWorkspaceRoot(resolvedPath)) {'],
    ['                if (!realSymlinkPath.startsWith(`${resolvedWorkspaceRoot}${path.sep}`)\n' +
     '                    && realSymlinkPath !== resolvedWorkspaceRoot) {',
     '                if (!inWorkspaceRoot(realSymlinkPath)) {'],
  ] },
  { file: 'modules/file-tree/file-tree.service.js', mark: '/* claude-studio patch: other drives */', edits: [
    ['            return { path: resolvedPath, suggestions };',
     '            /* claude-studio patch: other drives */\n' +
     "            const otherRoots = path.parse(resolvedPath).root === resolvedPath\n" +
     "                ? (process.env.WORKSPACES_ROOTS || '').split(';')\n" +
     '                    .filter((root) => root && path.resolve(root) !== path.resolve(resolvedPath))\n' +
     "                    .map((root) => ({ path: root, name: root, type: 'directory' }))\n" +
     '                : [];\n' +
     '            return { path: resolvedPath, suggestions: [...otherRoots, ...suggestions] };'],
  ] },
];

let failed = false;
for (const { file, mark, edits } of patches) {
  const full = path.join(base, file);
  let src = fs.readFileSync(full, 'utf8');
  if (src.includes(mark)) continue;
  const eol = src.includes('\r\n') ? '\r\n' : '\n';
  const missing = edits.find(([from]) => !src.includes(from.replace(/\n/g, eol)));
  if (missing) {
    console.error('patch-cloudcli: code changed upstream, not patched (expected CloudCLI 1.37.4): ' + full);
    failed = true;
    continue;
  }
  for (const [from, to] of edits) src = src.replace(from.replace(/\n/g, eol), to.replace(/\n/g, eol));
  fs.writeFileSync(full, src);
  console.log('patch-cloudcli: patched ' + full);
}
process.exit(failed ? 1 : 0);

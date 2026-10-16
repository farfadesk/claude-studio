// claude-studio patches for CloudCLI 1.37.4 (pinned). Idempotent; run by local-ai/ia-locale.ps1 before the
// server starts. Exits 1 if some code changed upstream (that patch is then skipped, the others still apply).
// 1. utils.js: upstream accepts one WORKSPACES_ROOT (default: home) and a drive root like C:\ never matches
//    (it compares against "C:\\" + "\\"). WORKSPACES_ROOTS="C:\;M:\" allows any folder on those drives;
//    FORBIDDEN_WORKSPACE_PATHS (C:\Windows, Program Files...) still apply.
// 2. file-tree.service.js: the folder browser can only go up, so at a drive root it also lists the other roots.
// 3. claude-models.provider.js: a "Local" model first and by default, before the Claude models.
// 4. claude-runtime.provider.js: a "Local" turn runs with IA_LOCALE_LOCAL_ENV (LM Studio, IA locale plugin with
//    the skill router, claude.ai connectors off); every other model uses the user's Claude account as is.
// 5. frontend bundle: only the Claude provider (no Cursor, Codex, OpenCode tabs or pickers).
import fs from 'fs';
import path from 'path';

const pkg = path.join(process.env.APPDATA, 'npm/node_modules/@cloudcli-ai/cloudcli');
const server = (f) => path.join(pkg, 'dist-server/server', f);
const bundle = fs.readdirSync(path.join(pkg, 'dist/assets')).find((f) => /^index-.*\.js$/.test(f));

const patches = [
  { file: server('shared/utils.js'), mark: '/* claude-studio patch: several roots */', edits: [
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
  { file: server('modules/file-tree/file-tree.service.js'), mark: '/* claude-studio patch: other drives */', edits: [
    ['            return { path: resolvedPath, suggestions };',
     '            /* claude-studio patch: other drives */\n' +
     '            const otherRoots = path.parse(resolvedPath).root === resolvedPath\n' +
     "                ? (process.env.WORKSPACES_ROOTS || '').split(';')\n" +
     '                    .filter((root) => root && path.resolve(root) !== path.resolve(resolvedPath))\n' +
     "                    .map((root) => ({ path: root, name: root, type: 'directory' }))\n" +
     '                : [];\n' +
     '            return { path: resolvedPath, suggestions: [...otherRoots, ...suggestions] };'],
  ] },
  { file: server('modules/providers/list/claude/claude-models.provider.js'), mark: '/* claude-studio patch: local model */', edits: [
    ['export const CLAUDE_PREDEFINED_MODELS = {\n    OPTIONS: [\n',
     'export const CLAUDE_PREDEFINED_MODELS = {\n    OPTIONS: [\n' +
     '        /* claude-studio patch: local model */\n' +
     '        {\n' +
     "            value: 'local',\n" +
     "            label: `Local (${JSON.parse(process.env.IA_LOCALE_LOCAL_ENV || '{}').ANTHROPIC_MODEL || 'LM Studio'})`,\n" +
     "            description: 'Modele local via LM Studio : rien ne sort du PC, aucun token Claude.',\n" +
     "            effort: { default: 'low', values: [{ value: 'low' }, { value: 'medium' }, { value: 'high' }] },\n" +
     '        },\n'],
    ["    DEFAULT: 'default',\n};", "    DEFAULT: 'local',\n};"],
  ] },
  { file: server('modules/providers/list/claude/claude-runtime.provider.js'), mark: '/* claude-studio patch: local model */', edits: [
    ['    applyClaudeEffort(sdkOptions, resolveClaudeEffort(sdkOptions.model, effort, options.effortModels || CLAUDE_PREDEFINED_MODELS));\n',
     '    applyClaudeEffort(sdkOptions, resolveClaudeEffort(sdkOptions.model, effort, options.effortModels || CLAUDE_PREDEFINED_MODELS));\n' +
     '    /* claude-studio patch: local model */\n' +
     "    if (sdkOptions.model === 'local') {\n" +
     "        const localEnv = JSON.parse(process.env.IA_LOCALE_LOCAL_ENV || '{}');\n" +
     '        sdkOptions.env = { ...sdkOptions.env, ...localEnv };\n' +
     '        sdkOptions.model = localEnv.ANTHROPIC_MODEL;\n' +
     '        delete sdkOptions.effort;\n' +
     '    }\n'],
  ] },
  { file: path.join(pkg, 'dist/assets', bundle), mark: '/*claude-studio patch: claude only*/', prepend: true, edits: [
    ['["claude","cursor","codex","opencode"]', '["claude"]', 'all'],
    [',{id:"codex",label:"Codex"},{id:"cursor",label:"Cursor"},{id:"opencode",label:"OpenCode"}', ''],
    [',{id:"codex",name:"OpenAI"},{id:"cursor",name:"Cursor"},{id:"opencode",name:"OpenCode"}', ''],
  ] },
];

let failed = false;
for (const { file, mark, edits, prepend } of patches) {
  let src = fs.readFileSync(file, 'utf8');
  if (src.includes(mark)) continue;
  const eol = src.includes('\r\n') ? '\r\n' : '\n';
  const fix = (s) => s.replace(/\n/g, eol);
  const missing = edits.find(([from]) => !src.includes(fix(from)));
  if (missing) {
    console.error('patch-cloudcli: code changed upstream, not patched (expected CloudCLI 1.37.4): ' + file);
    failed = true;
    continue;
  }
  for (const [from, to, all] of edits) src = all ? src.split(fix(from)).join(fix(to)) : src.replace(fix(from), fix(to));
  fs.writeFileSync(file, prepend ? mark + src : src);
  console.log('patch-cloudcli: patched ' + file);
}
process.exit(failed ? 1 : 0);

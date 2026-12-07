# Sourced by the tapes under Hide. Needs SAY_ONCE_PLUGIN (path to the plugin folder, "solution/").
# Makes a throwaway project in a temp folder and a neutral copy of the plugin.
DEMO=$(mktemp -d -t demo.XXXXXX)
DEMO_PLUGIN=$(mktemp -d -t demo-plugin.XXXXXX)
cp -r "$SAY_ONCE_PLUGIN/." "$DEMO_PLUGIN/"
mkdir -p "$DEMO/generated" "$DEMO/.claude"
cd "$DEMO"
git init -q
git config user.name "Ana Souza"
git config user.email ana@example.com
printf '{ "name": "demo", "scripts": { "gen": "node scripts/gen.js" } }\n' > package.json
printf 'export const VERSION = "1.0.0";\n' > generated/version.ts
printf '{ "claudeMdExcludes": ["%s/.claude/CLAUDE.md"] }\n' "$HOME" > .claude/settings.local.json
printf '.claude/\n.say-once/\n' >> .git/info/exclude
git add package.json generated
git commit -qm "chore: sample project"
export CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false
demo_claude() { claude --permission-mode default --setting-sources project,local --plugin-dir "$DEMO_PLUGIN" "$@"; }
PS1='$ '
clear

# Sourced by the tapes under Hide. Usage: source setup-demo.sh <scene>   (s1 .. s7)
# Needs SAY_ONCE_PLUGIN (path to "solution/") and SAY_ONCE_STATE (a file in a temp folder).
# s6 is made by record.sh (it needs the rule id for the tape); the tape then uses `attach`.
# Each scene gets its own throwaway project in a temp folder, except s5, which continues s1.
# Sets DEMO, DEMO_PLUGIN, RULE and the function demo_claude; leaves the screen clear.
scene=$1
ALLOW='["Bash(say-once:*)", "Bash(*say-once*)", "Bash(npm run:*)", "Bash(git:*)", "Bash(cat:*)", "Bash(ls:*)", "Bash(grep:*)", "Bash(echo:*)", "Bash(date:*)", "Bash(sed:*)", "Bash(head:*)", "Skill(say-once:say-once)"]'
if [ "$scene" = s5 ] || [ "$scene" = attach ]; then
  DEMO=$(sed -n 1p "$SAY_ONCE_STATE"); DEMO_PLUGIN=$(sed -n 2p "$SAY_ONCE_STATE"); RULE=$(sed -n 3p "$SAY_ONCE_STATE")
  cd "$DEMO"
  # The project of scene 1 ran in default mode; from here on the allow list keeps the prompts the same.
  if [ "$scene" = s5 ]; then
    printf '{ "claudeMdExcludes": ["%s/.claude/CLAUDE.md"], "permissions": { "allow": %s } }\n' "$HOME" "$ALLOW" > .claude/settings.local.json
  fi
else
  DEMO=$(mktemp -d -t demo.XXXXXX)
  DEMO_PLUGIN=$(mktemp -d -t demo-plugin.XXXXXX)
  printf '%s\n%s\n' "$DEMO" "$DEMO_PLUGIN" > "$SAY_ONCE_STATE"
  cp -r "$SAY_ONCE_PLUGIN/." "$DEMO_PLUGIN/"
  mkdir -p "$DEMO/.claude"
  cd "$DEMO"
  git init -q -b main
  git config user.name "Ana Souza"
  git config user.email ana@example.com
  printf '{ "name": "demo", "scripts": { "gen": "node scripts/gen.js" } }\n' > package.json
  allow=''
  if [ "$scene" != s1 ]; then
    allow=", \"permissions\": { \"allow\": $ALLOW }"
  fi
  printf '{ "claudeMdExcludes": ["%s/.claude/CLAUDE.md"]%s }\n' "$HOME" "$allow" > .claude/settings.local.json
  printf '.claude/\n.say-once/\n' >> .git/info/exclude
  export PATH="$DEMO_PLUGIN/bin:$PATH"
  case "$scene" in
    s2|s6)
      mkdir -p generated server
      printf 'export const VERSION = "1.0.0";\n' > generated/version.ts
      printf 'export const name = "app";\n' > server/app.ts
      git add -A . ;;
    s3)
      git add package.json; git commit -qm "chore: sample project"
      git checkout -q -b redesign
      printf 'body { layout: new; }\n' > layout.css
      git add layout.css; git commit -qm "feat: the new layout"
      git checkout -q main ;;
    s4)
      printf '%s\n' '{ "name": "demo", "scripts": { "check": "echo lint ok" } }' > package.json
      git add package.json ;;
    *) git add package.json ;;
  esac
  git add -A . 2>/dev/null
  git commit -qm "chore: sample project" 2>/dev/null || true
  case "$scene" in
    s2) say-once add --text "Never edit anything in generated/: it is built by npm run gen" \
          --why "it is built by npm run gen" --quote "Never edit anything in generated/" \
          --by person --path 'generated/**' >/dev/null ;;
    s6) say-once add --text "Never edit anything in generated/: it is built by npm run gen" \
          --why "it is built by npm run gen" --quote "Never edit anything in generated/" \
          --by person --path 'generated/**' >/dev/null
        RULE=$(say-once list | awk 'NR==1{print $1}')
        printf '%s\n' "$RULE" >> "$SAY_ONCE_STATE" ;;
    s7) say-once add --text "We use pnpm, not npm" --why "the lockfile is shared" \
          --quote "we use pnpm" --by person >/dev/null ;;
  esac
fi
export PATH="$DEMO_PLUGIN/bin:$PATH"
export CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false
[ "$scene" = s4 ] && export npm_config_logs_max=0
mode=acceptEdits; [ "$scene" = s1 ] && mode=default
demo_claude() { claude --permission-mode "$mode" --setting-sources project,local --plugin-dir "$DEMO_PLUGIN" "$@"; }
PS1='$ '
clear

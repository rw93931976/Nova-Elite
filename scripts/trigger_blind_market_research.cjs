const fs = require('fs');
const path = require('path');

const envPath = path.join(__dirname, '..', '.env');
const envLocalPath = path.join(__dirname, '..', '.env.local');
const env = {};

for (const p of [envPath, envLocalPath]) {
    if (!fs.existsSync(p)) continue;
    fs.readFileSync(p, 'utf8')
        .split(/\r?\n/)
        .forEach((line) => {
            const parts = line.split('=');
            if (parts.length >= 2) {
                const k = parts[0].trim();
                let v = parts.slice(1).join('=').trim();
                if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
                    v = v.slice(1, -1);
                }
                env[k] = v;
            }
        });
}

const supabaseUrl = env['VITE_SUPABASE_URL'] || env['SUPABASE_URL'];
const supabaseKey = env['SUPABASE_SERVICE_ROLE_KEY'] || env['VITE_SUPABASE_ANON_KEY'];

if (!supabaseUrl || !supabaseKey) {
    console.error('Missing Supabase credentials in .env / .env.local');
    process.exit(1);
}

const promptPath = path.join(
    __dirname,
    '..',
    'nova-data',
    'directives',
    'Blind_Market_Research_RUN_PROMPT.md'
);
const raw = fs.readFileSync(promptPath, 'utf8');
const marker = '---\n\nYou are a market research analyst';
const idx = raw.indexOf(marker);
const prompt = idx >= 0 ? raw.slice(idx + 4) : raw;

async function main() {
    console.log('Run A: blind market discovery (Tavily via sovereign-brain)...');

    const payload = {
        input: prompt,
        persona:
            'Blind market research mode. Use live web search only. No confirmation bias. Real URLs required.',
        silent: true,
    };

    const response = await fetch(`${supabaseUrl}/functions/v1/sovereign-brain`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${supabaseKey}`,
        },
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        console.error('Failed:', response.status, await response.text());
        process.exit(1);
    }

    const data = await response.json();
    const outDir = path.join(__dirname, '..', 'nova-data', 'research', 'blind-rerun-2026');
    fs.mkdirSync(outDir, { recursive: true });
    const outFile = path.join(outDir, 'Run_A_Cursor_Nova.md');
    const body = data.response || JSON.stringify(data, null, 2);
    fs.writeFileSync(outFile, body, 'utf8');

    console.log('\n--- RUN A REPORT BEGIN ---\n');
    console.log(body);
    console.log('\n--- RUN A REPORT END ---\n');
    console.log(`Saved: ${outFile}`);
}

main().catch((e) => {
    console.error(e.message);
    process.exit(1);
});

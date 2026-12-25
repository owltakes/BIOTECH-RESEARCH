import asyncio
import httpx
import os
from backend.agents.sec_helpers import fetch_xbrl_summary
from backend.llm import call_llm_text


async def debug_xbrl():
    cik = '0000704440'
    headers = {'User-Agent': os.getenv('SEC_USER_AGENT', 'test'), 'Accept': 'application/json'}
    async with httpx.AsyncClient(timeout=15.0, headers=headers) as client:
        resp = await client.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json')
        data = resp.json()
        facts = data.get('facts', {}).get('us-gaap', {})
        tag = 'CashAndCashEquivalentsAtCarryingValue'
        if tag in facts:
            units = facts[tag].get('units', {})
            print('cash tag units:', list(units.keys()))
            for uk, entries in units.items():
                print(f'  unit {uk}: {len(entries)} entries')
                for e in entries[:3]:
                    print('   ', e.get('form'), e.get('end'), e.get('val'))
        else:
            print('cash tag not found')

    print('fetch_xbrl_summary:', await fetch_xbrl_summary(cik))


async def test_llm():
    out = await call_llm_text('Reply OK', 'Say OK')
    print('LLM simple:', repr(out)[:100] if out else 'NONE')


async def main():
    await debug_xbrl()
    await test_llm()


asyncio.run(main())

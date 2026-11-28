import asyncio


async def run(ev):
    authored = await ev.invoke('author', timeout=360)
    library = ev.freeze(authored / '.orchflows/libraries/personal', 'personal')
    await asyncio.gather(
        ev.invoke('decision', entrypoint='personal:decision-brief', packages={'personal': library},
                  fixtures=ev.case.path / 'reuse/decision', timeout=150,
                  request='Use offers.json in this workspace. Write brief.json and required intermediate evidence here. '
                          'Apply the saved workflow and personal guidance; do not change the library. No external actions.'),
        ev.invoke('component', entrypoint='personal:summarize-offers', packages={'personal': library},
                  fixtures=ev.case.path / 'reuse/component', timeout=90,
                  request='Summarize offers.json into summary.json here using this component and its guidance. '
                          'Do not run the larger decision workflow or change the library. No external actions.'))

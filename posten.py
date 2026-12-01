name: Posten
on:
  schedule:
    - cron: "0 6 * * *"
    - cron: "0 7 * * *"
  workflow_dispatch:
    inputs:
      datum:
        description: "Datum JJJJ-MM-TT (leer = heute)"
        required: false
      modus:
        description: "test = nichts posten, live = wirklich posten"
        default: "test"
        type: choice
        options: [test, live]
permissions:
  contents: write
jobs:
  pruefen:
    runs-on: ubuntu-latest
    outputs:
      go: ${{ steps.z.outputs.go }}
    steps:
      - id: z
        run: |
          H=$(TZ=Europe/Berlin date +%H)
          if [ "${{ github.event_name }}" != "schedule" ] || [ "$H" = "08" ] || [ "$H" = "09" ]; then
            echo "go=true" >> $GITHUB_OUTPUT
          else
            echo "go=false" >> $GITHUB_OUTPUT
          fi
  posten:
    needs: pruefen
    if: needs.pruefen.outputs.go == 'true'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install pillow requests
      - run: python bot.py
        env:
          DATUM: ${{ inputs.datum }}
      - run: python posten.py vorbereiten
      - name: Bilder speichern
        run: |
          git config user.name "bot"
          git config user.email "bot@users.noreply.github.com"
          git add bilder
          git commit -m "Bilder" || echo "nichts neues"
          git push
          sleep 20
      - run: python posten.py senden
        env:
          MODUS: ${{ inputs.modus || vars.STANDARD_MODUS || 'test' }}
          META_PAGE_TOKEN: ${{ secrets.META_PAGE_TOKEN }}
          FB_PAGE_ID: ${{ secrets.FB_PAGE_ID }}
          IG_USER_ID: ${{ secrets.IG_USER_ID }}
      - name: Protokoll speichern
        run: |
          git add gepostet.txt || true
          git commit -m "Gepostet" || echo "nichts neues"
          git push

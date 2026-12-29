# Opportunity radar

A student prototype for Solvatten. It reads humanitarian reports, finds organisations that may need
safe water, and prepares a card and an email draft for each one. A person checks every card, and
nothing is sent automatically. This is not an official Solvatten document.

## How it works

![Workflow and architecture. Four steps run on your computer: collect reports from ReliefWeb without AI, score them with Gemini, research each organisation with an AI agent, and write a card with an email draft. The four steps work at the same time and Python checks every result. A person can correct them, checks every card and sends the emails by hand.](docs/diagram.png)

## Try the app (Windows)

You need a Windows computer, an internet connection and a Google account.

1. **Install Python** from [python.org/downloads](https://www.python.org/downloads/) (version 3.12 or
   newer), with the default options.
2. **Download this project**: on this page, press **Code**, then **Download ZIP**. Right click on the
   ZIP and choose **Extract All**.
3. **Open the app**: double click on `start_app.bat`. The first time, it installs what it needs. If
   Windows shows a blue warning because the file comes from the internet, press **More info** and
   then **Run anyway**.
4. **Connect Gemini**: the app opens in your browser and asks for a free Gemini key. Follow the three
   steps on the screen. You only do this once.
5. **Press "Find organisations"**: the four steps work at the same time, for some minutes.
6. **Check the results**: remove the reports that do not fit in step 2, correct the organisations that
   need you in step 3, and read every card in step 4. A card lets you use its email only when you have
   ticked all its checks.
7. **Download the list** of organisations, at the end of the page. It opens in Excel.

To stop the app, close its black window.

### Good to know

- The free version of Gemini has a daily limit and is sometimes busy. If a step does not finish, wait
  a little and press the button again: finished work is saved.
- Google can read what is sent to the free version of Gemini, so do not use confidential information.
- The key is saved only on your computer, in the file `.opportunity_radar_key` of your user folder.
  Delete that file to remove it.
- The app has been tested only on Windows 11.

## Costs and maintenance

The prototype costs nothing today, because it uses the free version of Gemini. This is the estimate for
real use at Solvatten, with about 150 reports and up to 20 new organisations a month:

| Type | Cost | What it is for | Time per month | SEK per month |
|:--|:--|:--|--:|--:|
| Tools | Gemini API (the AI), paid version | Scores reports, researches organisations, writes drafts | - | 15 |
| Tools | Reports and websites | ReliefWeb, Wikidata, official websites and PDF files | - | 0 |
| Tools | Python and its libraries | Open source software that runs the program | - | 0 |
| Tools | GitHub | Keeps the code and its history | - | 0 |
| Tools | Email and spreadsheet | Gmail and Excel, if the company already has them | - | 0 |
| Tools | Computer and internet | A normal Windows computer. No server needed | - | 0 |
| People | Check the cards | Up to 20 new cards, 10 minutes each | 3 h 20 min | 900 |
| People | Review the AI's work | Remove reports and correct about 4 descriptions | 40 min | 180 |
| People | Maintenance | Updates, websites that change, new versions of the AI | 2 h | 540 |
| **Total** | | | **6 h** | **1,635** |

Only once, to start: 7 hours, about SEK 1,890. This includes the installation, the paid AI key, the
criteria of the company, approved texts, privacy rules and training.

With paid Claude (Opus 5.6) instead of Gemini, the AI would cost about SEK 200 a month, and the total would
be about SEK 1,820. This is a calculation: the program has not been tested with Claude.

**How these numbers were calculated**

- **AI**: the use measured in the real program, multiplied by three to be safe. Prices of 29 December 2026.
- **People**: SEK 270 an hour. This is the average hourly wage in Sweden (SEK 205.80, Trading Economics,
  August 2026) plus 31.42% of employer contributions. The hours are estimates.
- **Not included**: VAT, answering the organisations, samples, travel and pilots.

## Limitations

| Limitation | What it means | How to reduce it |
|:--|:--|:--|
| The rules are an example | The score may not match what Solvatten really wants. | The team writes its own rules in `profile.md`. No programming is needed. |
| The AI changes its mind | The same report can get a different score on another day. | A person can remove reports, and correct the descriptions. |
| Only one source of news | It misses the opportunities that are not on ReliefWeb. | Add more sources, for example Devex or UNGM. |
| Some websites block programs | In a test, the tool found an email address for 2 of 5 organisations. | The card links to the website, and the person copies the address. |
| The free AI has limits | 20 requests a day for the main model, and sometimes it is busy. | Use a paid version: Gemini, about SEK 15 a month, or Claude, about SEK 200. |
| It is a small test | Quality was checked with 5 organisations. No real email was sent. | Use it for one month, and count the time saved and the replies. |

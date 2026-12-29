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

# Opportunity radar

A student prototype for Solvatten. It reads humanitarian reports, finds organisations that may need
safe water, and prepares a card and an email draft for each one. A person checks every step, and
nothing is sent automatically. This is not an official Solvatten document.

## How it works

![Workflow and architecture. Four steps run on your computer: collect reports from ReliefWeb without AI, score them with Gemini, research each organisation with an AI agent, and write a card with an email draft. After every step Python checks the result and a person decides before the next one.](docs/diagram.png)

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
5. **Follow the four steps**: press the button, read the result and tick the box to open the next step.

To stop the app, close its black window.

### Good to know

- The free version of Gemini has a daily limit and is sometimes busy. If a step does not finish, wait
  a little and press the button again: finished work is saved.
- Google can read what is sent to the free version of Gemini, so do not use confidential information.
- The key is saved only on your computer, in the file `.opportunity_radar_key` of your user folder.
  Delete that file to remove it.
- The app has been tested only on Windows 11.

import speech_recognition as sr

import pyttsx3

from datetime import datetime

def speak(text):
    engine = pyttsx3.init()
    engine.setProperty('rate', 150)  # Set speech rate
    engine.say(text)
    engine.runAndWait()

def get_audio():
    r = sr.Recognizer()

    with sr.Microphone() as source:
        print("Listening....")
        audio = r.listen(source)

    try:
        command = r.recognize_google(audio)
        print(f"You said: {command}")
        return command.lower()
    except sr.UnknownValueError:
        print("Sorry, I did not understand that.")
        return ""
    except sr.RequestError as e:
        print(f"Could not request results; {e}")
    return ""

def respond_command(command):
    if "time" in command:
        now = datetime.now()
        current_time = now.strftime("%H:%M:%S")
        speak(f"The current time is {current_time}")
    elif "date" in command:
        today = datetime.now().date()
        speak(f"Today's date is {today}")
    elif "hello" in command:
        speak("Hello! How can I assist you today?")
    elif "how are you" in command:
        speak("I'm just a program, but I'm functioning as expected!")
    elif "what is your name" in command:
        speak("I am your voice assistant.")
    elif "exit" in command or "quit" in command:
        speak("Goodbye! Have a great day!")
        return False
    else:
        speak("Sorry, I can't help with that.")
    return True

def main():

    speak("Voice assistant activated. How can I help you?..(say something!)")
    while True:
        command = get_audio()

        if command and not respond_command(command):
            break

if __name__ == "__main__":
    main()
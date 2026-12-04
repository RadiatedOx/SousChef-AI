import json
import threading
import customtkinter as ctk
from voice import speak, listen
from brain import get_recipe_steps, route_voice_command
from timers import TimerManager

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class KitchenAssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SousChef AI — Hands-Free Kitchen Assistant")
        self.geometry("950x650")
        self.minsize(850, 580)

        self.timers = TimerManager()
        self.steps = []
        self.full_recipe = ""
        self.current_index = 0
        self.running = True

        # 1. TOP BAR: YouTube Link / Dish Input
        top_frame = ctk.CTkFrame(self)
        top_frame.pack(side="top", fill="x", padx=20, pady=(15, 10))

        self.url_entry = ctk.CTkEntry(
            top_frame,
            placeholder_text="Type a dish name (e.g., Paneer Tikka) OR paste a YouTube link...",
            font=("Arial", 16),
            height=42
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(10, 10), pady=10)

        self.load_btn = ctk.CTkButton(
            top_frame,
            text="Get Recipe",
            font=("Arial", 16, "bold"),
            height=42,
            command=self.on_load_url_click
        )
        self.load_btn.pack(side="right", padx=(0, 10), pady=10)

        # 2. BOTTOM BAR: Pack BEFORE middle frame so buttons NEVER disappear
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(side="bottom", fill="x", padx=20, pady=(10, 15))

        for label, cmd in [
            ("◀ Back", self.prev_step),
            ("🔁 Repeat", self.repeat_step),
            ("Next ▶", self.next_step),
        ]:
            ctk.CTkButton(btn_frame, text=label, font=("Arial", 20, "bold"), height=55, command=cmd).pack(
                side="left", expand=True, fill="x", padx=10, pady=10
            )

        # 3. MAIN CONTENT: Step Display + Timers Sidebar
        mid_frame = ctk.CTkFrame(self, fg_color="transparent")
        mid_frame.pack(side="top", fill="both", expand=True, padx=20, pady=5)

        step_card = ctk.CTkFrame(mid_frame)
        step_card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        self.status_label = ctk.CTkLabel(
            step_card, text="Initializing...", font=("Arial", 16, "bold"), text_color="#4CC9F0"
        )
        self.status_label.pack(anchor="w", padx=25, pady=(15, 5))

        self.step_counter = ctk.CTkLabel(
            step_card, text="Ready to Cook", font=("Arial", 18), text_color="#A0A0A0"
        )
        self.step_counter.pack(anchor="w", padx=25)

        self.step_text = ctk.CTkLabel(
            step_card,
            text="Say a dish name or paste a YouTube link above!",
            font=("Arial", 26, "bold"),
            wraplength=540,
            justify="left"
        )
        self.step_text.pack(expand=True, fill="both", padx=25, pady=15)

        # Right: Active Timers Panel
        timer_panel = ctk.CTkFrame(mid_frame, width=250)
        timer_panel.pack(side="right", fill="y")
        timer_panel.pack_propagate(False)

        ctk.CTkLabel(timer_panel, text="ACTIVE TIMERS", font=("Arial", 18, "bold")).pack(pady=(20, 10))
        self.timer_label = ctk.CTkLabel(
            timer_panel, text="No active timers.", font=("Arial", 18), justify="left", wraplength=220
        )
        self.timer_label.pack(padx=15, pady=10, anchor="nw")

        self.refresh_timers_ui()
        threading.Thread(target=self.voice_loop, daemon=True).start()

    def refresh_timers_ui(self):
        self.timer_label.configure(text=self.timers.get_display_text())
        if self.running:
            self.after(1000, self.refresh_timers_ui)

    def set_status(self, text, color="#4CC9F0"):
        self.after(0, lambda: self.status_label.configure(text=text, text_color=color))

    def update_step_ui(self):
        if not self.steps:
            return
        step_str = self.steps[self.current_index].replace("*", "").replace("#", "")
        counter_str = f"Card {self.current_index + 1} of {len(self.steps)}"
        self.after(0, lambda: self.step_counter.configure(text=counter_str))
        self.after(0, lambda: self.step_text.configure(text=step_str))

    def load_recipe(self, source_text):
        self.set_status("🧠 Fetching & structuring recipe...", "#F72585")
        data = get_recipe_steps(source_text)

        if not isinstance(data, dict) or "error" in data:
            err_msg = data.get("error", "I couldn't load that recipe.") if isinstance(data, dict) else "Recipe error."
            speak(err_msg)
            return

        dish = data.get("dish", "your dish")
        ingredients = data.get("ingredients", [])
        raw_steps = data.get("steps", [])

        if not raw_steps:
            speak("I couldn't extract steps from that. Please try another dish or link.")
            return

        # Put EACH ingredient on its own separate card, followed by EACH step in exact order
        ordered_cards = []
        for idx, ing in enumerate(ingredients, start=1):
            ordered_cards.append(f"Ingredient {idx} of {len(ingredients)}: {ing}")

        for idx, step in enumerate(raw_steps, start=1):
            ordered_cards.append(f"Step {idx} of {len(raw_steps)}: {step}")

        self.full_recipe = json.dumps(data)
        self.steps = ordered_cards
        self.current_index = 0
        self.update_step_ui()
        speak(f"Loaded {dish}. {len(ingredients)} ingredients and {len(raw_steps)} steps. Here is the first ingredient.")
        speak(self.steps[0])

    def on_load_url_click(self):
        url = self.url_entry.get().strip()
        if url:
            threading.Thread(target=self.load_recipe, args=(url,), daemon=True).start()

    def next_step(self):
        if self.steps and self.current_index < len(self.steps) - 1:
            self.current_index += 1
            self.update_step_ui()
            threading.Thread(target=speak, args=(self.steps[self.current_index],), daemon=True).start()
        elif self.steps:
            threading.Thread(target=speak, args=("That was the final step! Enjoy your meal!",), daemon=True).start()

    def prev_step(self):
        if not self.steps:
            return
        if self.current_index > 0:
            self.current_index -= 1
            self.update_step_ui()
            threading.Thread(target=speak, args=(self.steps[self.current_index],), daemon=True).start()
        else:
            threading.Thread(target=speak, args=("You are already at the beginning.",), daemon=True).start()

    def repeat_step(self):
        if self.steps:
            threading.Thread(target=speak, args=(self.steps[self.current_index],), daemon=True).start()

    def voice_loop(self):
        speak("Kitchen dashboard ready! Say what you want to cook, or paste a YouTube link.")
        while self.running:
            self.set_status("🎙️ Listening...", "#06D6A0")
            speech = listen(is_command=bool(self.steps))
            if not speech:
                continue

            self.set_status(f'🗣️ Heard: "{speech}"', "#4CC9F0")

            if not self.steps:
                self.load_recipe(speech)
                continue

            action = route_voice_command(speech, self.steps[self.current_index], self.full_recipe)
            intent = action.get("intent")

            if intent == "next":
                self.next_step()
            elif intent == "back":
                self.prev_step()
            elif intent == "repeat":
                self.repeat_step()
            elif intent == "timer":
                mins = action.get("minutes", 5)
                label = action.get("label", "Cooking")
                self.timers.add_timer(mins, label)
                speak(f"Started a {mins} minute timer for {label}.")
            elif intent == "cancel_timer":
                if self.timers.cancel_timers():
                    speak("Timer canceled.")
                else:
                    speak("There are no active timers right now.")
            elif intent == "qa":
                speak(action.get("answer", "I am not sure about that."))
            elif intent == "stop":
                speak("Closing kitchen assistant. Goodbye!")
                self.running = False
                self.after(0, self.destroy)
                break


if __name__ == "__main__":
    app = KitchenAssistantApp()
    app.mainloop()

# 90-second walkthrough

Use a fresh [native sandbox](../../README.md#native-windows-x64) with synthetic data. Prepare the recording before the timed narration. The example assumes it is before 19:00 with bedtime after 21:30. For a late-night demo use the recorded screenshots or run the browser journey with its daytime timezone. The timings are a narration plan. No timed recording is claimed.

| Seconds | Action |
| --- | --- |
| 0-12 | Open sandbox. Explain the signed test account. Enter Guitar as an interest, enable reminders, memory and local journal indexing, then save preferences. |
| 12-25 | In Planner add Practice guitar from 19:00 to 19:30. Link a reminder and confirm the preview. |
| 25-40 | Set Busy until to 21:00. Preview the move. Show the saved time and the proposed change side by side. |
| 40-50 | Approve and open Today. Point out the new 21:00 activity and its linked alert. |
| 50-60 | In Routines create Water with a 1200 ml target and 200 ml serving. Log one serving and undo. |
| 60-70 | In Journal save "Reviewed pagination tests", summarize through today and search for pagination. |
| 70-82 | Save "Short practice sessions" in Memory and confirm. Reopen the sandbox and recall "short practice". Forget the entry and show the empty search. |
| 82-90 | In Assistant search free resources for "python programming". Return to Today, clock out and show the optional personal suggestion. |

The sandbox runs local semantic search. It does not call Groq or send Telegram messages. For the assistant scheduling example show the [tested requests](../../backend/tests/test_assistant.py) and [preview and approval test](../../backend/tests/test_chat.py). A request missing the day and recurrence should prompt clarification.

For judging, submit the approved repository URL, exact tested SHA, evidence link and local setup. Add a hosted URL only after verifying it. Do not upload environment files, test databases, browser traces or model weights.

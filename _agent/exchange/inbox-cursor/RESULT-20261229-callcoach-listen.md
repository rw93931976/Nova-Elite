# RESULT: Call Coach listen fallback

Date: 2026-12-29

## Approach used

Fallback. While Kate is on a call, her transcript is fed to Call Coach's matcher. Call Coach makes the first jump. Kate corrects only if that page is wrong. Call Coach's own listener stays on for when Kate is not connected.

## What the live call showed

Call: `/root/nova/logs/voice-archive/20261229T175609Z_ray-nova-7393f40b.full.txt`

Kate's session was the phone app, profile mobile. Call Coach was Chrome, opened by Open Call Coach.vbs.

During that call Call Coach kept posting, but it never recorded the review, GBP, or social lines. Kate heard them. She did not call the jump tool. A refresh during the call reset the silent switch, and she spoke.

## What the audio tests showed

Injected text was not used as proof.

- With Kate not connected, playing the review line through the speakers, Call Coach's own listener heard it. The first partial, "I don't have time", jumped to the time-pain page. The full review line then corrected that to Review Reply Desk.
- With Kate connected on this PC, the same spoken line was heard by both. Call Coach's own listener was not reliable enough to be the path while she is connected: the live phone call recorded none of those words.
- After the fallback, a real Kate session heard the spoken review line. Call Coach jumped to Review Reply Desk and stayed there.
- From Social Desk, the spoken GBP line moved Call Coach to Google Presence Pulse.
- From Review Reply Desk, the spoken social line moved Call Coach to Social Desk. Kate also sent a correction after a second open Call Coach window posted an older page. Only one Call Coach window should be open.

The phone call and Call Coach do not share one microphone. The live miss was Call Coach's Chrome listener not recording the words Kate heard. That is why the fallback is in place.

## Other fixes

- A new Kate call clears the old heard line. Only words from the current call are kept.
- The Kate silent switch stays on across a refresh. Closing the page still ends the mute when the page stops checking in.
- Kate's Call Coach note now says a named job beats the general time-pain page.

## Backups

- Call Coach: `C:\Users\Ray\Desktop\MSAH Operator Notebook\Call Coach\_backup-20261229-callcoach-listen\`
- Droplet: `/root/nova/backups/20261229-callcoach-listen/`

## Restart

No call was open. `nova-voice` was restarted and the worker registered again.

## What Ray should do

Refresh the open Call Coach window once so it loads this change. Then start Kate on the phone and say the review line. Call Coach should move to Review Reply Desk.

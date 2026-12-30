# RESULT: Call Coach jump, Kate correction, mute switch, and new menus

Date: 2026-12-29

Backups:
- Call Coach: `C:\Users\Ray\Desktop\MSAH Operator Notebook\Call Coach\_backup-20261229-callcoach-fix\`
- Droplet: `/root/nova/backups/20261229-callcoach-fix/`

Cline was started with the background setup to draft the Call Coach and Kate changes. It was still writing drafts after the live fix had already been checked, so those drafts were not installed. The installed change is the one tested below.

## Why Call Coach did not jump

The review sentence itself is understood. Handing `Well, it's reviews sitting unanswered I don't have time to get to` to Call Coach already picks Review Reply Desk.

The listener was throwing that sentence away when speech recognition had not marked it final and the line was longer than 4 words. This sentence is 12 words. On the evidence call, Call Coach never recorded those words. The page stayed on Social Desk. The sticky Back change did not cause this. After the fix, the same sentence still jumps, and Back still works.

Kate did not correct it because her Call Coach note treated the tapped page name as the prospect's question. She compared Social Desk with Social Desk and sent Social Desk again. One later turn also hit the tool-call limit.

## What changed

Call Coach now acts on a matching line even before speech recognition marks it final. It also sends the heard words to Kate, not a "(tapped) page name" label.

Kate's Call Coach note now says what was heard and which page is showing. She judges from what was said on the call. She jumps only when the showing page is wrong, and never to the page already showing. The nephew rule and the "unless it is wrong" line are gone. The jump tool stays available, and a second jump on the same turn is refused.

Kate's silence now comes only from the **Kate silent** switch on the Call Coach page. Opening the page, or saying Call Coach, does not mute her. The switch starts OFF. While it is ON, the model decides whether Ray is talking to her, including when speech-to-text writes Kate as K. A brief answer is allowed, then she goes quiet again. Closing the page turns the mute off. If the page stops checking in, the mute also ends.

Ray's later approval replaced the old top and bottom jump menus. Home is unchanged. On a wide screen, the same ten buttons sit in a left column that stays put while scrolling and does not cover the page or the top banners. On a phone-width screen, a Menu button sits beside Back and opens that same list.

## Tests

- Reviews sentence from Social Desk: Call Coach moved to Review Reply Desk.
- Social Desk forced, with those review words: Kate's model called the jump to Review Reply Desk. A jump back to Social Desk while Social Desk was showing was refused.
- Mute switch: started OFF, turned ON, turned OFF. Closing the bridge ended the mute.
- While muted, the model treated `Kate.`, `K.`, and `Kate, what page should this be?` as Ray talking to her. It did not treat the review sentence as Ray talking to her.
- Desktop 1280 and phone 390: home unchanged; inner pages no longer show the old top or bottom jump strips; desktop left column stayed visible after scrolling and did not cover the page or banners; phone Menu opened the same ten buttons and Claire opened from that list.

## Restart

No call was open. `nova-voice` was restarted. The voice worker registered again, and the health check returned ok.

## What Ray should try

Reload Call Coach. On a practice line about reviews sitting unanswered, the page should move to Review Reply Desk by itself. Turn **Kate silent** ON only when he wants her quiet. Say Kate, or K, if he wants a short answer. Close the page when the practice call is done.

// Answers prepared for the page, so a visitor can try Dash without an account.
export type Style = 'spoken' | 'points' | 'detailed'
export type Ask = { id: string; topic: string; ask: string; notes?: string; answers: Record<Style, string>; without?: Record<Style, string> }

/** The one the first screen plays. */
export const HERO: Ask = {
    id: 'project', topic: 'About you', ask: 'Tell me about a project you are proud of.', notes: 'Looked up in Résumé 2026.pdf',
    answers: {
      spoken: "Last spring I moved our shop's orders online. The queue at the counter was the real problem, so I started with collection orders only and trained two people each week. After a month the queue was gone at lunch, and the team asked to add deliveries. I'm proud that they run it now.",
      points: "- **What:** our shop's orders, moved online\n- **Problem:** a long queue at the counter\n- **What I did:** collection first, two people trained each week\n- **What came of it:** no queue at lunch after a month",
      detailed: "**In short:** I moved our shop's orders online, and the team runs it now.\n\n**The problem:** people gave up when they saw the queue at lunch.\n\n**What I did:** I began with collection orders only, and trained two people each week.\n\n**What came of it:** after a month the queue was gone, and the team asked for deliveries.",
    },
    without: {
      spoken: "Pick something you finished and still use as an example. Say what was wrong before, what you did yourself, and what changed afterwards. One number helps, such as how many people use it. Add your résumé to Dash and the answer will use your own work.",
      points: '- Pick a project you **finished**\n- Say what was wrong before\n- Say what **you** did, not the team\n- End with what changed\n- Add your résumé to use your own work',
      detailed: '**A shape that works:** the situation, what you did, and what came of it.\n\n**Choose:** something finished, with a result you can show.\n\n**Avoid:** listing tools. People remember the problem and the change.\n\n**Tip:** add your résumé to Dash and the answer will use your own work.',
    },
  }

export const ASKS: Ask[] = [
  {
    id: 'guest', topic: 'Any job', ask: 'How do you deal with an upset customer?', notes: 'Looked up in Refund rules.docx',
    answers: {
      spoken: "I let them finish first, then I say what I heard so they know I listened. Last May a customer's order was given to someone else. I packed it again within five minutes and called her that evening. She still orders every week.",
      points: "- **Let them finish**, then repeat what you heard\n- **Example:** an order that was given to someone else\n- **What I did:** packed it again in five minutes, and called that evening\n- **What came of it:** she still orders every week",
      detailed: "**In short:** I listen until they are done, name the problem, and fix one thing at once.\n\n**An example:** last May an order was handed to the wrong person.\n\n**What I did:** I packed it again within five minutes, then called the customer that evening.\n\n**What came of it:** she still orders every week, and we now read the name out loud at the counter.",
    },
    without: {
      spoken: "Start with one real moment. Say what the person was upset about, what you did in the first minute, and how it ended. Listening before explaining is what most people want to hear. Add your notes to Dash and the answer will use your own example.",
      points: '- Pick **one real moment**\n- Say what upset them, in one line\n- Say what you did **in the first minute**\n- End with how it turned out\n- Add your notes to use your own example',
      detailed: '**A shape that works:** what happened, what you did first, and how it ended.\n\n**Say early:** that you let them finish before you explained anything.\n\n**Avoid:** blaming the customer or a colleague.\n\n**Tip:** add your notes to Dash and the answer will use your own example.',
    },
  },
  {
    id: 'release', topic: 'Meetings', ask: 'Why did the release move to Thursday?', notes: 'Looked up in Monday planning.md',
    answers: {
      spoken: "The payment provider changes its sandbox on Wednesday, and we didn't want to ship the day before that. Moving to Thursday gives us one full day of tests against the new version. Nothing else in the plan has changed.",
      points: '- Payment sandbox **changes on Wednesday**\n- Thursday gives **one full day** of tests\n- The rest of the plan is **unchanged**',
      detailed: "**In short:** we moved one day so we can test against the new payment sandbox.\n\n**Why it matters:** the old sandbox closes on Wednesday. Shipping on Tuesday would have meant testing something that no longer exists.\n\n**What stays:** the scope, the demo on Friday, and the people on call.",
    },
    without: {
      spoken: "I don't have the reason in front of me. Let me check the planning notes and come back to you today. Add your meeting notes to Dash and it can look this up for you.",
      points: "- The reason isn't in your notes yet\n- Offer to check and reply **today**\n- Add meeting notes and Dash can **look it up**",
      detailed: "**In short:** nothing Dash can see explains the move, and it won't guess.\n\n**What to say:** offer to check the planning notes and reply today.\n\n**Next time:** add the notes under Documents and Dash will answer from them.",
    },
  },
  {
    id: 'hash', topic: 'Programming', ask: 'What happens when two keys collide in a hash table?',
    answers: {
      spoken: "Both keys point at the same slot, so the table needs a plan. The common one is to keep a short list in that slot and look through it. Another is to try the next free slot. Either way it stays fast as long as the table grows before it gets crowded.",
      points: '- Two keys, **one slot**\n- **Chaining:** keep a short list there\n- **Open addressing:** try the next free slot\n- Stays fast if the table **grows in time**',
      detailed: '**In short:** both keys land in one slot, and the table has to keep them apart.\n\n**Two ways:** keep a small list in the slot, or move on to the next free one.\n\n**Cost:** constant time on average, linear if everything collides.\n\n**Worth saying:** growing the table at about three quarters full keeps collisions rare.',
    },
  },
]

// Answers prepared for the page, so a visitor can try Dash without an account.
export type Style = 'spoken' | 'points' | 'detailed'
export type Ask = { id: string; topic: string; ask: string; notes?: string; answers: Record<Style, string>; without?: Record<Style, string> }

/** The one the first screen plays. */
export const HERO: Ask = {
    id: 'project', topic: 'About you', ask: 'Tell me about a project you are proud of.', notes: 'Résumé: booking service, 40 teams',
    answers: {
      spoken: "I built a booking service that forty teams now use every day. People kept reserving the same room twice, so I watched how they worked before writing anything. The fix was to hold a room for two minutes while someone fills in the form. Double bookings stopped, and I learned to look at the habit before the code.",
      points: '- **What:** a booking service, used by 40 teams\n- **Problem:** the same room reserved twice\n- **What I did:** held a room for two minutes while the form is open\n- **What I learned:** watch how people work first',
      detailed: "**In short:** I built a booking service that 40 teams rely on.\n\n**The problem:** two people could reserve one room, because the check ran only when the form was sent.\n\n**What I did:** I sat with three teams, then added a two-minute hold when a form opens.\n\n**What came of it:** double bookings stopped. I would add a visible countdown sooner next time.",
    },
    without: {
      spoken: "Pick something you finished and still use as an example. Say what was wrong before, what you did yourself, and what changed afterwards. One number helps, such as how many people use it. Add your résumé to Dash and the answer will use your own work.",
      points: '- Pick a project you **finished**\n- Say what was wrong before\n- Say what **you** did, not the team\n- End with what changed\n- Add your résumé to use your own work',
      detailed: '**A shape that works:** the situation, what you did, and what came of it.\n\n**Choose:** something finished, with a result you can show.\n\n**Avoid:** listing tools. People remember the problem and the change.\n\n**Tip:** add your résumé to Dash and the answer will use your own work.',
    },
  }

export const ASKS: Ask[] = [
  {
    id: 'guest', topic: 'Any job', ask: 'How do you deal with an upset customer?', notes: 'Notes: front desk, busy days',
    answers: {
      spoken: "I let them finish first, then I say what I heard so they know I listened. Last May a guest found her room already taken. I moved her to a free one within five minutes and checked on her later that day. She still books with us.",
      points: '- **Let them finish**, then repeat what you heard\n- **Example:** a guest whose room was already taken\n- **What I did:** a free room within five minutes, and a visit later\n- **What came of it:** she still books with us',
      detailed: "**In short:** I listen until they are done, name the problem, and fix one thing at once.\n\n**An example:** last May a guest arrived to a room that was already in use.\n\n**What I did:** I moved her within five minutes, then checked on her that afternoon.\n\n**What came of it:** she still books with us, and we now hold rooms while a form is open.",
    },
    without: {
      spoken: "Start with one real moment. Say what the person was upset about, what you did in the first minute, and how it ended. Listening before explaining is what most people want to hear. Add your notes to Dash and the answer will use your own example.",
      points: '- Pick **one real moment**\n- Say what upset them, in one line\n- Say what you did **in the first minute**\n- End with how it turned out\n- Add your notes to use your own example',
      detailed: '**A shape that works:** what happened, what you did first, and how it ended.\n\n**Say early:** that you let them finish before you explained anything.\n\n**Avoid:** blaming the customer or a colleague.\n\n**Tip:** add your notes to Dash and the answer will use your own example.',
    },
  },
  {
    id: 'release', topic: 'Meetings', ask: 'Why did the release move to Thursday?', notes: 'Notes: Monday planning',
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

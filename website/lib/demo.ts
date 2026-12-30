// Answers prepared for the page, so a visitor can try Dash without an account.
export type Style = 'spoken' | 'points' | 'detailed'
export type Ask = { id: string; topic: string; ask: string; notes?: string; answers: Record<Style, string>; without?: Record<Style, string> }

/** The one the first screen plays. */
export const HERO: Ask = {
  id: 'budget', topic: 'Meetings', ask: 'What did we agree about the budget last week?', notes: 'Looked up in Monday notes.docx',
  answers: {
    spoken: 'We kept the total the same and moved a part of it from print to online ads. Mia sends the new split on Friday, and we look at it again at the end of the month.',
    points: '- **Total:** stays the same\n- **Change:** a part moves from print to online ads\n- **Next:** Mia sends the new split on Friday',
    detailed: '**In short:** the total stays the same, and a part of it moves from print to online ads.\n\n**Next:** Mia sends the new split on Friday.\n\n**After that:** we look at the numbers again at the end of the month.',
  },
}

export const ASKS: Ask[] = [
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
    id: 'client', topic: 'Client call', ask: 'Can you have it ready two weeks earlier?', notes: 'Looked up in Project plan.docx',
    answers: {
      spoken: "Not all of it, but the part you need for the fair, yes. The booking page can be ready on the 14th if we get your texts by Friday. The rest stays on the 28th, so nothing gets rushed.",
      points: '- **Yes** to the booking page, on the 14th\n- We need your texts **by Friday**\n- The rest stays on **the 28th**',
      detailed: '**In short:** the booking page can come two weeks earlier, the rest can not.\n\n**What we need:** your texts by Friday.\n\n**Why not all of it:** the payment part still has a week of tests, and they should not be cut.',
    },
    without: {
      spoken: "I'd like to check the plan before I promise a date. Which part do you need first? I'll send you an honest answer today.",
      points: "- Don't promise a date **yet**\n- Ask which part they need **first**\n- Offer an answer **today**",
      detailed: '**In short:** ask which part matters most before you name a date.\n\n**What to say:** you check the plan and answer today.\n\n**Next time:** add the project plan under Documents and Dash will answer from it.',
    },
  },
  {
    id: 'numbers', topic: 'Team meeting', ask: 'How did the newsletter do last month?', notes: 'Looked up in March report.pdf',
    answers: {
      spoken: 'More people opened it, but fewer clicked. The shorter subject lines worked. The links were too far down, so in April we put the first one at the top.',
      points: '- **Opened:** more than in February\n- **Clicked:** fewer\n- **Next:** the first link moves to the top',
      detailed: '**In short:** more people opened it, and fewer clicked.\n\n**What worked:** shorter subject lines.\n\n**What did not:** the links were too far down the page.\n\n**Next:** in April the first link moves to the top.',
    },
    without: {
      spoken: "I don't have the numbers here. I'll send them round after this call, with the two things we want to change.",
      points: '- The numbers are not in your notes yet\n- Offer to send them **after the call**\n- Add the report and Dash can **look it up**',
      detailed: "**In short:** Dash can't see the numbers, and it won't guess.\n\n**What to say:** you send them after the call.\n\n**Next time:** add the report under Documents.",
    },
  },
]

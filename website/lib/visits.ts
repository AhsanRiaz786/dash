// Which project collects the visits. While it is empty nobody is asked and nothing is loaded.
// With a number here, public/_headers has to allow the two hosts that scripts/check.mjs names.
export const CLARITY: string = process.env.NEXT_PUBLIC_CLARITY ?? ''

// The client's 300 sample chats, replayed with backend/run_samples.py on 27 December 2026.
// Right means: the parcel in the fake TMS was changed exactly as the sample expects.
export const evaluation = {
  total: 300,
  right: 300,
  groups: [
    { name: "New day booked", right: 97, total: 97 },
    { name: "Address corrected", right: 55, total: 55 },
    { name: "Switched to prepaid", right: 31, total: 31 },
    { name: "Return confirmed", right: 26, total: 26 },
    { name: "Said STOP", right: 15, total: 15 },
    { name: "Nothing should change", right: 76, total: 76 }, // silent, angry, off topic, asks for a discount
  ],
};

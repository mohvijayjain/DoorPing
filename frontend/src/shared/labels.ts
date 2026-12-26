// The TMS sends codes like COD_NOT_READY. People should see normal words.
export const PROBLEMS: Record<string, string> = {
  CUSTOMER_NOT_REACHABLE: "Customer unreachable",
  FUTURE_DELIVERY_REQUESTED: "Requested later delivery",
  ADDRESS_ISSUE: "Address issue",
  COD_NOT_READY: "Payment issue",
  CUSTOMER_REFUSED: "Customer refused",
};
export const problemName = (code: string) => PROBLEMS[code] ?? code.replaceAll("_", " ").toLowerCase();

export const LANGUAGES: Record<string, string> = { en: "English", hinglish: "Hinglish", hi: "Hindi", ta: "Tamil" };

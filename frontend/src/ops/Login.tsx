import { useState } from "react";
import { ApiError, post } from "../shared/api";
import { Button } from "../shared/Button";
import { Logo } from "../shared/Logo";

export function Login({ onDone }: { onDone: () => void }) {
  const [password, setPassword] = useState("");
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);

  async function signIn() {
    setBusy(true);
    try {
      await post("/ops/login", { password });
      onDone();
    } catch (failure) {
      setProblem(failure instanceof ApiError ? failure.message : "No connection. Please try again.");
      setBusy(false);
    }
  }

  return (
    <main className="grid min-h-dvh place-items-center bg-wine p-4">
      <form onSubmit={(event) => { event.preventDefault(); signIn(); }} className="w-full max-w-[380px] rounded-[20px] bg-white p-7">
        <span className="grid size-13 place-items-center rounded-2xl bg-wine"><Logo /></span>
        <h1 className="mt-4 text-[28px] leading-tight font-bold">DoorPing ops console</h1>
        <p className="mt-1 text-soft">Sign in to see failed deliveries and chats.</p>
        {/* Shown only for judging, with sandbox data. Remove it before real use. */}
        <p className="mt-5 rounded-lg bg-[#fdf0cb] px-3.5 py-2.5">Demo password: <b className="select-all">doorping-judge-2026</b></p>
        <label className="mt-5 block font-medium" htmlFor="password">Password</label>
        <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} className="mt-1 min-h-12 w-full rounded-lg border border-[#cfc6c9] px-3.5" />
        {problem && <p role="alert" className="mt-2 text-[#a3182c]">{problem}</p>}
        <Button main disabled={busy} className="mt-4 min-h-12 w-full">{busy ? "Signing in…" : "Sign in"}</Button>
      </form>
    </main>
  );
}

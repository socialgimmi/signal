import { NextResponse } from "next/server";
import { COOKIE, DAYS, makeToken, passwordMatches } from "@/lib/auth";

export async function POST(request: Request) {
  const password = process.env.SITE_PASSWORD;
  const given = (await request.formData()).get("password");
  const go = (path: string) => new NextResponse(null, { status: 303, headers: { Location: path } });
  if (!password) return go("/login?errore=configurazione");
  if (typeof given !== "string" || given.length > 200 || !passwordMatches(given, password)) {
    await new Promise((r) => setTimeout(r, 1000)); // rallenta i tentativi ripetuti
    return go("/login?errore=password");
  }
  const response = go("/");
  response.cookies.set(COOKIE, makeToken(password, Date.now()), {
    httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/", maxAge: DAYS * 86_400,
  });
  return response;
}

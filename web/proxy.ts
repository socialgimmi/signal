import { type NextRequest, NextResponse } from "next/server";
import { COOKIE, tokenValid } from "@/lib/auth";

export function proxy(request: NextRequest) {
  if (tokenValid(request.cookies.get(COOKIE)?.value, process.env.SITE_PASSWORD, Date.now())) return NextResponse.next();
  if (request.nextUrl.pathname.startsWith("/api/")) return NextResponse.json({ error: "Accesso richiesto" }, { status: 401 });
  return NextResponse.redirect(new URL("/login", request.url), 303);
}

export const config = { matcher: ["/((?!login$|api/login$|_next/static/|favicon.ico$|icon.svg$).*)"] };

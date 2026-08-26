import { NextResponse } from "next/server";
import { currentMember, viewOf, ViewContext } from "./auth";
import type { Member } from "./db";

export const json = (data: unknown, status = 200) => NextResponse.json(data as object, { status });
export const bad = (error: string, status = 400) => NextResponse.json({ error }, { status });

export async function requireMember(): Promise<Member | null> {
  return currentMember();
}

/** 로그인한 사람과 그 사람이 볼 화면의 주인. 보호자는 대상자의 화면을 읽는다. */
export async function requireView(): Promise<ViewContext | null> {
  const m = await currentMember();
  return m ? viewOf(m) : null;
}

/** 보호자는 읽기 전용이다. 설정을 바꾸는 길목에서 이걸 부른다. */
export const readOnly = () => bad("보호자 계정은 설정을 바꿀 수 없습니다.", 403);

export function fieldsOf(body: Record<string, unknown>, keys: string[]): Record<string, string> {
  const out: Record<string, string> = {};
  for (const k of keys) if (typeof body[k] === "string") out[k] = (body[k] as string).trim();
  return out;
}

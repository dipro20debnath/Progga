import { describe, expect, it } from "vitest";
import { cleanForSpeech, detectLanguage, SentenceSplitter } from "./speech";

describe("SentenceSplitter", () => {
  it("emits sentences as soon as they complete", () => {
    const s = new SentenceSplitter();
    expect(s.push("Hello there, how ")).toEqual([]);
    expect(s.push("are you today? I missed ")).toEqual(["Hello there, how are you today?"]);
    expect(s.push("you a lot.")).toEqual([]);
    expect(s.flush()).toEqual(["I missed you a lot."]);
  });

  it("handles Bangla dari (।)", () => {
    const s = new SentenceSplitter();
    expect(s.push("তুমি কেমন আছো আজকে? আমি খুব ভালো আছি। ")).toEqual([
      "তুমি কেমন আছো আজকে?",
      "আমি খুব ভালো আছি।",
    ]);
  });

  it("cuts only the first long clause at a comma for a fast start", () => {
    const s = new SentenceSplitter();
    expect(s.push("I was thinking about you all day today, and ")).toEqual([
      "I was thinking about you all day today,",
    ]);
    expect(s.push("honestly, it made me smile. ")).toEqual(["and honestly, it made me smile."]);
  });

  it("merges very short fragments with the next sentence", () => {
    const s = new SentenceSplitter();
    expect(s.push("Hi! ")).toEqual([]);
    expect(s.push("It is so good to see you. ")).toEqual(["Hi! It is so good to see you."]);
  });
});

describe("cleanForSpeech", () => {
  it("strips markdown and emoji", () => {
    expect(cleanForSpeech("**Hey** there 😊 [link](http://x)")).toBe("Hey there link");
  });
});

describe("detectLanguage", () => {
  it("detects bangla and english", () => {
    expect(detectLanguage("আমি তোমাকে মিস করেছি")).toBe("bn");
    expect(detectLanguage("I missed you")).toBe("en");
  });
});

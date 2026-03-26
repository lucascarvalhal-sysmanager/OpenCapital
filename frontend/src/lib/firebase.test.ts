import { describe, expect, it, vi, beforeEach } from "vitest";

const mockSetPersistence = vi.fn().mockResolvedValue(undefined);
const mockBrowserLocalPersistence = { type: "LOCAL" };
const mockAuth = { name: "test-auth" };

vi.mock("firebase/auth", () => ({
  getAuth: () => mockAuth,
  setPersistence: (...args: unknown[]) => mockSetPersistence(...args),
  browserLocalPersistence: mockBrowserLocalPersistence,
}));

vi.mock("firebase/app", () => ({
  getApps: () => [{ name: "test" }],
  initializeApp: vi.fn(),
}));

vi.mock("firebase/firestore", () => ({
  getFirestore: () => ({}),
}));

// Stub window+env so initializeFirebaseAuth does not return null
vi.stubGlobal("window", {});
vi.stubEnv("NEXT_PUBLIC_FIREBASE_API_KEY", "test");
vi.stubEnv("NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN", "test");
vi.stubEnv("NEXT_PUBLIC_FIREBASE_PROJECT_ID", "test");
vi.stubEnv("NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET", "test");
vi.stubEnv("NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID", "test");
vi.stubEnv("NEXT_PUBLIC_FIREBASE_APP_ID", "test");

describe("ensurePersistence", () => {
  beforeEach(() => {
    vi.resetModules();
    mockSetPersistence.mockClear();
    mockSetPersistence.mockResolvedValue(undefined);
  });

  it("calls setPersistence with browserLocalPersistence", async () => {
    const { ensurePersistence } = await import("./firebase");

    await ensurePersistence();

    expect(mockSetPersistence).toHaveBeenCalledOnce();
    expect(mockSetPersistence).toHaveBeenCalledWith(
      mockAuth,
      mockBrowserLocalPersistence,
    );
  });

  it("is idempotent — second call does not call setPersistence again", async () => {
    const { ensurePersistence } = await import("./firebase");

    await ensurePersistence();
    await ensurePersistence();

    expect(mockSetPersistence).toHaveBeenCalledOnce();
  });

  it("propagates errors from setPersistence", async () => {
    mockSetPersistence.mockRejectedValueOnce(new Error("storage unavailable"));
    const { ensurePersistence } = await import("./firebase");

    await expect(ensurePersistence()).rejects.toThrow("storage unavailable");
  });
});

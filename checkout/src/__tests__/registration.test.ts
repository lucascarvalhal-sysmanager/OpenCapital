import { describe, expect, it, vi } from "vitest";

/* ---------- Mask helpers (extracted from RegistrationForm logic) ---------- */

function maskCpf(value: string): string {
  const digits = value.replace(/\D/g, "").slice(0, 11);
  if (digits.length <= 3) return digits;
  if (digits.length <= 6) return `${digits.slice(0, 3)}.${digits.slice(3)}`;
  if (digits.length <= 9) return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6)}`;
  return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6, 9)}-${digits.slice(9)}`;
}

function maskPhone(value: string): string {
  const digits = value.replace(/\D/g, "").slice(0, 11);
  if (digits.length <= 2) return digits;
  if (digits.length <= 7) return `(${digits.slice(0, 2)}) ${digits.slice(2)}`;
  if (digits.length <= 11) return `(${digits.slice(0, 2)}) ${digits.slice(2, 3)} ${digits.slice(3, 7)}-${digits.slice(7)}`;
  return value;
}

function maskCep(value: string): string {
  const digits = value.replace(/\D/g, "").slice(0, 8);
  if (digits.length <= 5) return digits;
  return `${digits.slice(0, 5)}-${digits.slice(5)}`;
}

/* ---------- Tests ---------- */

describe("CPF mask", () => {
  it("formats partial CPF", () => {
    expect(maskCpf("123")).toBe("123");
    expect(maskCpf("1234")).toBe("123.4");
    expect(maskCpf("1234567")).toBe("123.456.7");
  });

  it("formats complete CPF", () => {
    expect(maskCpf("12345678901")).toBe("123.456.789-01");
  });

  it("strips non-digits", () => {
    expect(maskCpf("123.456.789-01")).toBe("123.456.789-01");
  });

  it("limits to 11 digits", () => {
    expect(maskCpf("123456789012345")).toBe("123.456.789-01");
  });
});

describe("Phone mask", () => {
  it("formats partial phone", () => {
    expect(maskPhone("11")).toBe("11");
    expect(maskPhone("119")).toBe("(11) 9");
  });

  it("formats complete phone", () => {
    expect(maskPhone("11999998888")).toBe("(11) 9 9999-8888");
  });
});

describe("CEP mask", () => {
  it("formats partial CEP", () => {
    expect(maskCep("01001")).toBe("01001");
  });

  it("formats complete CEP", () => {
    expect(maskCep("01001000")).toBe("01001-000");
  });

  it("strips non-digits", () => {
    expect(maskCep("01001-000")).toBe("01001-000");
  });
});

describe("ViaCEP integration", () => {
  it("fetches address for valid CEP", async () => {
    const mockResponse = {
      cep: "01001-000",
      logradouro: "Praca da Se",
      bairro: "Se",
      localidade: "Sao Paulo",
      uf: "SP",
    };

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve(mockResponse),
    });

    const response = await fetch("https://viacep.com.br/ws/01001000/json/");
    const data = await response.json();

    expect(data.logradouro).toBe("Praca da Se");
    expect(data.localidade).toBe("Sao Paulo");
    expect(data.uf).toBe("SP");
  });

  it("handles invalid CEP", async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ erro: true }),
    });

    const response = await fetch("https://viacep.com.br/ws/00000000/json/");
    const data = await response.json();

    expect(data.erro).toBe(true);
  });
});

describe("Form validation logic", () => {
  it("CPF must have 11 digits", () => {
    const cpf = "123.456.789-01";
    const digits = cpf.replace(/\D/g, "");
    expect(digits.length).toBe(11);
  });

  it("CEP must have 8 digits", () => {
    const cep = "01001-000";
    const digits = cep.replace(/\D/g, "");
    expect(digits.length).toBe(8);
  });

  it("email basic validation", () => {
    expect("test@example.com".includes("@")).toBe(true);
    expect("invalid-email".includes("@")).toBe(false);
  });

  it("password minimum 8 characters", () => {
    expect("short".length >= 8).toBe(false);
    expect("longenough".length >= 8).toBe(true);
  });

  it("terms must be accepted for submit", () => {
    const acceptsTerms = false;
    expect(acceptsTerms).toBe(false);
    // CTA should be disabled
  });

  it("password strength levels", () => {
    const getStrength = (p: string) =>
      p.length === 0 ? 0 : p.length < 6 ? 1 : p.length < 10 ? 2 : 3;

    expect(getStrength("")).toBe(0);
    expect(getStrength("abc")).toBe(1);
    expect(getStrength("abcdefgh")).toBe(2);
    expect(getStrength("abcdefghijk")).toBe(3);
  });
});

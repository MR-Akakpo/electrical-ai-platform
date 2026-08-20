"use client";

import { useState } from "react";

// HARMONIC_COMPACT_UI_V5
// HARMONIC_FULL_WIDTH_V5B

type UnknownRecord = Record<string, unknown>;

type HarmonicPoint = {
  order: number;
  amplitude_percent: string | number;
};

type HarmonicSectionProps = {
  formData?: unknown;
  setFormData?: unknown;
  updateFormData?: (field: string, value: unknown) => void;
  onFieldChange?: (field: string, value: unknown) => void;
  onUpdate?: (field: string, value: unknown) => void;
  className?: string;
  [key: string]: unknown;
};

type FieldValueHandler = (
  field: string,
  value: unknown,
) => void;

type SetFormDataHandler = (
  updater: (previous: unknown) => UnknownRecord,
) => void;

const COMMON_HARMONIC_ORDERS = [3, 5, 7, 9, 11, 13];

function isRecord(
  value: unknown,
): value is UnknownRecord {
  return (
    typeof value === "object" &&
    value !== null &&
    !Array.isArray(value)
  );
}

function asRecord(
  value: unknown,
): UnknownRecord {
  return isRecord(value) ? value : {};
}

function asString(
  value: unknown,
): string | null {
  if (
    typeof value === "string" &&
    value.trim() !== ""
  ) {
    return value.trim();
  }

  return null;
}

function asFiniteNumber(
  value: unknown,
): number | null {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) {
    return null;
  }

  const parsed = Number(value);

  return Number.isFinite(parsed)
    ? parsed
    : null;
}

function getMode(
  formData: UnknownRecord,
): string {
  return (
    asString(formData.harmonic_data_mode) ??
    asString(formData.harmonicDataMode) ??
    "unavailable"
  );
}

function getInputValue(
  formData: UnknownRecord,
  ...keys: string[]
): string | number {
  for (const key of keys) {
    const value = formData[key];

    if (
      typeof value === "number" &&
      Number.isFinite(value)
    ) {
      return value;
    }

    if (typeof value === "string") {
      return value;
    }
  }

  return "";
}

function normalizeSpectrum(
  value: unknown,
): HarmonicPoint[] {
  if (!Array.isArray(value)) {
    return [];
  }

  const map = new Map<number, HarmonicPoint>();

  for (const rawPoint of value) {
    if (!isRecord(rawPoint)) {
      continue;
    }

    const order =
      asFiniteNumber(rawPoint.order);

    if (
      order === null ||
      !Number.isInteger(order) ||
      order < 2 ||
      order > 50
    ) {
      continue;
    }

    const rawAmplitude =
      rawPoint.amplitude_percent;

    const amplitude =
      typeof rawAmplitude === "number" &&
      Number.isFinite(rawAmplitude)
        ? rawAmplitude
        : typeof rawAmplitude === "string"
          ? rawAmplitude
          : "";

    map.set(order, {
      order,
      amplitude_percent: amplitude,
    });
  }

  return Array.from(map.values()).sort(
    (a, b) => a.order - b.order,
  );
}

function ensureCommonSpectrum(
  value: unknown,
): HarmonicPoint[] {
  const normalized =
    normalizeSpectrum(value);

  const map = new Map<number, HarmonicPoint>();

  for (const point of normalized) {
    map.set(point.order, point);
  }

  for (const order of COMMON_HARMONIC_ORDERS) {
    if (!map.has(order)) {
      map.set(order, {
        order,
        amplitude_percent: "",
      });
    }
  }

  return Array.from(map.values()).sort(
    (a, b) => a.order - b.order,
  );
}

function findDominant(
  spectrum: HarmonicPoint[],
): HarmonicPoint | null {
  let dominant: HarmonicPoint | null = null;
  let maximumAmplitude = -1;

  for (const point of spectrum) {
    const amplitude =
      asFiniteNumber(
        point.amplitude_percent,
      );

    if (
      amplitude === null ||
      amplitude <= 0
    ) {
      continue;
    }

    if (
      amplitude > maximumAmplitude ||
      (
        amplitude === maximumAmplitude &&
        dominant !== null &&
        point.order < dominant.order
      )
    ) {
      dominant = point;
      maximumAmplitude = amplitude;
    }
  }

  return dominant;
}

function formatValue(
  value: number,
  maximumFractionDigits = 2,
): string {
  return value.toLocaleString(
    "fr-FR",
    {
      maximumFractionDigits,
    },
  );
}

export function HarmonicSection(
  props: HarmonicSectionProps,
) {
  const formData =
    asRecord(props.formData);

  const mode =
    getMode(formData);

  const className =
    asString(props.className) ?? "";

  const spectrum =
    mode === "measured"
      ? ensureCommonSpectrum(
          formData.harmonic_spectrum_percent,
        )
      : normalizeSpectrum(
          formData.harmonic_spectrum_percent,
        );

  const dominant =
    findDominant(spectrum);

  const fundamentalFrequency =
    asFiniteNumber(
      formData.frequency_hz,
    );

  const dominantFrequency =
    dominant !== null &&
    fundamentalFrequency !== null &&
    fundamentalFrequency > 0
      ? dominant.order *
        fundamentalFrequency
      : null;

  const [showAddOrder, setShowAddOrder] =
    useState(false);

  const [newOrder, setNewOrder] =
    useState("17");

  const applyPatch = (
    patch: UnknownRecord,
  ) => {
    const handler =
      props.updateFormData ??
      props.onFieldChange ??
      props.onUpdate;

    if (typeof handler === "function") {
      const typedHandler =
        handler as FieldValueHandler;

      Object.entries(patch).forEach(
        ([field, value]) => {
          typedHandler(field, value);
        },
      );

      return;
    }

    const setFormData =
      props.setFormData;

    if (typeof setFormData === "function") {
      const typedSetFormData =
        setFormData as SetFormDataHandler;

      typedSetFormData(
        (previous: unknown) => ({
          ...asRecord(previous),
          ...patch,
        }),
      );
    }
  };

  const applySpectrum = (
    nextSpectrum: HarmonicPoint[],
  ) => {
    const normalized =
      ensureCommonSpectrum(
        nextSpectrum,
      );

    const nextDominant =
      findDominant(normalized);

    applyPatch({
      harmonic_spectrum_percent:
        normalized,

      dominant_harmonic_order:
        nextDominant
          ? nextDominant.order
          : "",

      dominantHarmonicOrder:
        nextDominant
          ? nextDominant.order
          : "",
    });
  };

  const updateMode = (
    value: string,
  ) => {
    const patch: UnknownRecord = {
      harmonic_data_mode: value,
      harmonicDataMode: value,
    };

    if (value !== "measured") {
      patch.thdi_percent = "";
      patch.thdv_percent = "";

      patch.thdiPercent = "";
      patch.thdvPercent = "";

      patch.dominant_harmonic_order = "";
      patch.dominantHarmonicOrder = "";

      patch.harmonic_spectrum_percent = [];
    } else {
      patch.harmonic_spectrum_percent =
        ensureCommonSpectrum(
          formData.harmonic_spectrum_percent,
        );

      const nextDominant =
        findDominant(
          ensureCommonSpectrum(
            formData.harmonic_spectrum_percent,
          ),
        );

      patch.dominant_harmonic_order =
        nextDominant
          ? nextDominant.order
          : "";

      patch.dominantHarmonicOrder =
        nextDominant
          ? nextDominant.order
          : "";
    }

    applyPatch(patch);
  };

  const updateMeasuredNumber = (
    canonicalField: string,
    aliasField: string,
    rawValue: string,
  ) => {
    const value =
      rawValue === ""
        ? ""
        : Number(rawValue);

    applyPatch({
      [canonicalField]: value,
      [aliasField]: value,
    });
  };

  const updateSpectrumAmplitude = (
    order: number,
    rawValue: string,
  ) => {
    const value =
      rawValue === ""
        ? ""
        : Number(rawValue);

    applySpectrum(
      spectrum.map((point) =>
        point.order === order
          ? {
              ...point,
              amplitude_percent: value,
            }
          : point,
      ),
    );
  };

  const customOrders =
    spectrum.filter(
      (point) =>
        !COMMON_HARMONIC_ORDERS.includes(
          point.order,
        ),
    );

  const removeCustomOrder = (
    order: number,
  ) => {
    if (
      COMMON_HARMONIC_ORDERS.includes(
        order,
      )
    ) {
      return;
    }

    applySpectrum(
      spectrum.filter(
        (point) =>
          point.order !== order,
      ),
    );
  };

  const availableOrders =
    Array.from(
      { length: 49 },
      (_, index) => index + 2,
    ).filter(
      (order) =>
        !spectrum.some(
          (point) =>
            point.order === order,
        ),
    );

  const resolvedNewOrder =
    availableOrders.includes(
      Number(newOrder),
    )
      ? Number(newOrder)
      : availableOrders[0] ?? null;

  const addSpectrumOrder = () => {
    if (
      resolvedNewOrder === null
    ) {
      return;
    }

    const nextSpectrum = [
      ...spectrum,
      {
        order: resolvedNewOrder,
        amplitude_percent: "",
      },
    ];

    applySpectrum(nextSpectrum);

    const remainingOrders =
      Array.from(
        { length: 49 },
        (_, index) => index + 2,
      ).filter(
        (candidate) =>
          !nextSpectrum.some(
            (point) =>
              point.order === candidate,
          ),
      );

    setNewOrder(
      remainingOrders.length > 0
        ? String(
            remainingOrders[0],
          )
        : "",
    );

    setShowAddOrder(false);
  };

  const renderSpectrumInput = (
    point: HarmonicPoint,
    removable: boolean,
  ) => (
    <div
      key={point.order}
      className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white px-3 py-2.5"
    >
      <div className="w-12 shrink-0">
        <div className="text-sm font-bold text-slate-950">
          H{point.order}
        </div>

        <div className="text-[10px] text-slate-500">
          Ordre {point.order}
        </div>
      </div>

      <div className="relative min-w-0 flex-1">
        <input
          type="number"
          min={0}
          step={0.1}
          inputMode="decimal"
          aria-label={`Amplitude H${point.order}`}
          value={
            point.amplitude_percent
          }
          onChange={(event) =>
            updateSpectrumAmplitude(
              point.order,
              event.target.value,
            )
          }
          className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 pr-8 text-sm font-semibold text-slate-950 outline-none transition focus:border-fuchsia-400 focus:bg-white focus:ring-4 focus:ring-fuchsia-100"
        />

        <span className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-xs font-semibold text-slate-500">
          %
        </span>
      </div>

      {removable ? (
        <button
          type="button"
          onClick={() =>
            removeCustomOrder(
              point.order,
            )
          }
          aria-label={`Retirer H${point.order}`}
          title="Retirer cet ordre"
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-lg text-slate-400 transition hover:bg-slate-100 hover:text-slate-800"
        >
          &times;
        </button>
      ) : null}
    </div>
  );

  return (
    <section
      className={`rounded-3xl border border-slate-200 bg-white p-6 shadow-sm ${className}`}
      data-harmonic-section="engineering-input"
    >
      <div>
        <div className="text-xs font-bold uppercase tracking-[0.18em] text-fuchsia-700">
          Qualit&eacute; de l&apos;&eacute;nergie
        </div>

        <h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-950">
          Analyse harmonique
        </h2>

        <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
          Influence des harmoniques sur le courant,
          la tension, le conducteur neutre et le
          dimensionnement thermique du c&acirc;ble.
        </p>
      </div>

      <div className="mt-5">
        <label
          htmlFor="harmonic-data-mode"
          className="block text-sm font-semibold text-slate-900"
        >
          Niveau de donn&eacute;es disponible
        </label>

        <select
          id="harmonic-data-mode"
          value={mode}
          onChange={(event) =>
            updateMode(
              event.target.value,
            )
          }
          className="mt-2 w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-900 outline-none transition focus:border-fuchsia-400 focus:ring-4 focus:ring-fuchsia-100"
        >
          <option value="unavailable">
            Non disponibles
          </option>

          <option value="estimated">
            Estimation prudente
          </option>

          <option value="measured">
            Mesures disponibles
          </option>
        </select>
      </div>

      {mode === "measured" ? (
        <div className="mt-5 border-t border-slate-100 pt-5">

          {/* MESURES GLOBALES */}

          <div>
            <div className="text-sm font-bold text-slate-950">
              Mesures globales
            </div>

            <p className="mt-1 text-xs leading-5 text-slate-500">
              Valeurs relev&eacute;es par l&apos;analyseur
              de r&eacute;seau ou issues d&apos;un rapport
              de qualit&eacute; de l&apos;&eacute;nergie.
            </p>
          </div>

          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <div>
              <label
                htmlFor="harmonic-thdi"
                className="text-xs font-bold uppercase tracking-wide text-slate-700"
              >
                THDi (%)
              </label>

              <div className="relative mt-2">
                <input
                  id="harmonic-thdi"
                  type="number"
                  min={0}
                  step={0.1}
                  inputMode="decimal"
                  value={getInputValue(
                    formData,
                    "thdi_percent",
                    "thdiPercent",
                  )}
                  onChange={(event) =>
                    updateMeasuredNumber(
                      "thdi_percent",
                      "thdiPercent",
                      event.target.value,
                    )
                  }
                  className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-3 pr-10 text-base font-semibold text-slate-950 outline-none transition focus:border-fuchsia-400 focus:ring-4 focus:ring-fuchsia-100"
                />

                <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-sm font-semibold text-slate-500">
                  %
                </span>
              </div>

              <p className="mt-1.5 text-[11px] text-slate-500">
                Distorsion harmonique du courant
              </p>
            </div>

            <div>
              <label
                htmlFor="harmonic-thdv"
                className="text-xs font-bold uppercase tracking-wide text-slate-700"
              >
                THDv (%)
              </label>

              <div className="relative mt-2">
                <input
                  id="harmonic-thdv"
                  type="number"
                  min={0}
                  step={0.1}
                  inputMode="decimal"
                  value={getInputValue(
                    formData,
                    "thdv_percent",
                    "thdvPercent",
                  )}
                  onChange={(event) =>
                    updateMeasuredNumber(
                      "thdv_percent",
                      "thdvPercent",
                      event.target.value,
                    )
                  }
                  className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-3 pr-10 text-base font-semibold text-slate-950 outline-none transition focus:border-fuchsia-400 focus:ring-4 focus:ring-fuchsia-100"
                />

                <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-sm font-semibold text-slate-500">
                  %
                </span>
              </div>

              <p className="mt-1.5 text-[11px] text-slate-500">
                Distorsion harmonique de la tension
              </p>
            </div>
          </div>


          {/* SPECTRE */}

          <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50/60 p-4">
            <div>
              <div className="text-sm font-bold text-slate-950">
                Spectre harmonique de courant
              </div>

              <p className="mt-1 text-xs leading-5 text-slate-500">
                Amplitude de chaque composante de courant en pourcentage
                du courant fondamental.
              </p>
            </div>

            <div className="mt-4 grid gap-2.5 md:grid-cols-2 2xl:grid-cols-3">
              {spectrum
                .filter((point) =>
                  COMMON_HARMONIC_ORDERS.includes(
                    point.order,
                  ),
                )
                .map((point) =>
                  renderSpectrumInput(
                    point,
                    false,
                  ),
                )}
            </div>

            {customOrders.length > 0 ? (
              <div className="mt-3">
                <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Ordres ajout&eacute;s
                </div>

                <div className="grid gap-2.5 md:grid-cols-2 2xl:grid-cols-3">
                  {customOrders.map(
                    (point) =>
                      renderSpectrumInput(
                        point,
                        true,
                      ),
                  )}
                </div>
              </div>
            ) : null}

            {availableOrders.length > 0 ? (
              <div className="mt-4">
                {!showAddOrder ? (
                  <button
                    type="button"
                    onClick={() =>
                      setShowAddOrder(true)
                    }
                    className="text-sm font-semibold text-fuchsia-700 transition hover:text-fuchsia-900"
                  >
                    + Ajouter un autre ordre
                  </button>
                ) : (
                  <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white p-3 sm:flex-row sm:items-center">
                    <select
                      id="harmonic-new-order"
                      value={
                        resolvedNewOrder !== null
                          ? String(
                              resolvedNewOrder,
                            )
                          : ""
                      }
                      onChange={(event) =>
                        setNewOrder(
                          event.target.value,
                        )
                      }
                      className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm font-semibold text-slate-900 outline-none focus:border-fuchsia-400 focus:ring-4 focus:ring-fuchsia-100"
                    >
                      {availableOrders.map(
                        (order) => (
                          <option
                            key={order}
                            value={order}
                          >
                            H{order} - ordre {order}
                          </option>
                        ),
                      )}
                    </select>

                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={
                          addSpectrumOrder
                        }
                        className="rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800"
                      >
                        Ajouter
                      </button>

                      <button
                        type="button"
                        onClick={() =>
                          setShowAddOrder(false)
                        }
                        className="rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-50"
                      >
                        Annuler
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : null}
          </div>


          {/* ANALYSE AUTOMATIQUE */}

          <div className="mt-4 rounded-2xl border border-fuchsia-200 bg-fuchsia-50/50 px-4 py-4">
            <div className="text-xs font-bold uppercase tracking-[0.12em] text-fuchsia-700">
              Analyse automatique
            </div>

            {dominant ? (
              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="text-lg font-bold text-slate-950">
                  H{dominant.order} dominant
                </span>

                <span
                  className="text-slate-300"
                  aria-hidden="true"
                >
                  &bull;
                </span>

                <span className="text-sm font-semibold text-slate-700">
                  {formatValue(
                    Number(
                      dominant.amplitude_percent,
                    ),
                  )}{" "}
                  %
                </span>

                {dominantFrequency !== null ? (
                  <>
                    <span
                      className="text-slate-300"
                      aria-hidden="true"
                    >
                      &bull;
                    </span>

                    <span className="text-sm font-semibold text-slate-700">
                      {formatValue(
                        dominantFrequency,
                        1,
                      )}{" "}
                      Hz
                    </span>
                  </>
                ) : null}
              </div>
            ) : (
              <div className="mt-2 text-sm font-semibold text-slate-700">
                En attente de donn&eacute;es spectrales
              </div>
            )}

            <p className="mt-1 text-xs text-slate-500">
              Composante de courant de plus forte amplitude du spectre renseign&eacute;.
            </p>
          </div>
        </div>
      ) : null}


      {mode === "estimated" ? (
        <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3">
          <div className="text-sm font-semibold text-amber-950">
            Analyse sur donn&eacute;es estim&eacute;es
          </div>

          <p className="mt-1 text-xs leading-5 text-amber-900/80">
            Sans mesure spectrale, aucun ordre dominant
            n&apos;est attribu&eacute;. L&apos;analyse reste
            prudente et indicative.
          </p>
        </div>
      ) : null}


      {mode === "unavailable" ? (
        <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3">
          <div className="text-sm font-semibold text-slate-800">
            Aucune mesure harmonique renseign&eacute;e
          </div>

          <p className="mt-1 text-xs leading-5 text-slate-600">
            Le dimensionnement peut &ecirc;tre poursuivi,
            mais aucune analyse harmonique d&eacute;taill&eacute;e
            ne sera &eacute;tablie.
          </p>
        </div>
      ) : null}
    </section>
  );
}

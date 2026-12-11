import { useState } from "react";
import {
  Fuel,
  MapPin,
  Pencil,
  Plus,
  Power,
  Trash2,
  X,
} from "lucide-react";

import {
  listFuelAlerts,
  createFuelAlert,
  updateFuelAlert,
  deleteFuelAlert,
  toggleFuelAlert,
} from "../services/fuelAlertService.js";

import { getErrorMessage } from "../services/client.js";
import useFetch from "../services/useFetch.js";

import {
  EmptyState,
  ErrorBox,
  Loading,
  PageHeader,
} from "../components/ui.jsx";

const INITIAL_FORM = {
  fuel_type: "petrol",
  target_price: "",
  region: "",
};

function formatPrice(value) {
  if (value === null || value === undefined) return "Not notified yet";

  return `?${Number(value).toFixed(2)}`;
}

export default function FuelAlerts() {
  const { data, loading, error, reload } = useFetch(listFuelAlerts, []);

  const [form, setForm] = useState(INITIAL_FORM);
  const [editingId, setEditingId] = useState(null);
  const [saving, setSaving] = useState(false);
  const [busyId, setBusyId] = useState(null);
  const [formError, setFormError] = useState("");
  const [actionError, setActionError] = useState("");

  const alerts = Array.isArray(data) ? data : [];

  function handleChange(event) {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value,
    }));
  }

  function resetForm() {
    setForm(INITIAL_FORM);
    setEditingId(null);
    setFormError("");
  }

  function startEditing(alert) {
    setEditingId(alert.id);
    setForm({
      fuel_type: alert.fuel_type,
      target_price: String(alert.target_price),
      region: alert.region || "",
    });
    setFormError("");
    setActionError("");

    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");
    setActionError("");

    const targetPrice = Number(form.target_price);

    if (!Number.isFinite(targetPrice) || targetPrice <= 0) {
      setFormError("Please enter a valid target price greater than zero.");
      return;
    }

    const payload = {
      fuel_type: form.fuel_type,
      target_price: targetPrice,
      region: form.region.trim() || null,
    };

    setSaving(true);

    try {
      if (editingId !== null) {
        await updateFuelAlert(editingId, payload);
      } else {
        await createFuelAlert(payload);
      }

      resetForm();
      await reload();
    } catch (err) {
      setFormError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function handleToggle(alert) {
    setBusyId(alert.id);
    setActionError("");

    try {
      await toggleFuelAlert(alert.id);
      await reload();
    } catch (err) {
      setActionError(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete(alert) {
    const confirmed = window.confirm(
      `Are you sure you want to delete this ${alert.fuel_type} price alert?`
    );

    if (!confirmed) return;

    setBusyId(alert.id);
    setActionError("");

    try {
      await deleteFuelAlert(alert.id);

      if (editingId === alert.id) {
        resetForm();
      }

      await reload();
    } catch (err) {
      setActionError(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Fuel Price Alerts"
        subtitle="Set your target fuel prices and manage alerts for your preferred region."
      />

      {/* Create / Edit Alert */}
      <section className="card space-y-5">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-tint text-forest">
            {editingId !== null ? <Pencil size={21} /> : <Plus size={22} />}
          </div>

          <div>
            <h2 className="text-lg font-semibold text-deep">
              {editingId !== null ? "Edit fuel alert" : "Create a fuel alert"}
            </h2>
            <p className="text-sm text-sage">
              Choose a fuel type and the price you want to track.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="fuel_type" className="label">
                Fuel type
              </label>
              <select
                id="fuel_type"
                name="fuel_type"
                value={form.fuel_type}
                onChange={handleChange}
                className="input w-full"
              >
                <option value="petrol">Petrol</option>
                <option value="diesel">Diesel</option>
              </select>
            </div>

            <div>
              <label htmlFor="target_price" className="label">
                Target price (? per litre)
              </label>
              <input
                id="target_price"
                name="target_price"
                type="number"
                min="0.01"
                step="0.01"
                required
                value={form.target_price}
                onChange={handleChange}
                placeholder="e.g. 95.00"
                className="input w-full"
              />
            </div>
          </div>

          <div>
            <label htmlFor="region" className="label">
              Region <span className="font-normal text-sage">(optional)</span>
            </label>
            <input
              id="region"
              name="region"
              type="text"
              maxLength={100}
              value={form.region}
              onChange={handleChange}
              placeholder="e.g. Siliguri"
              className="input w-full"
            />
          </div>

          {formError && (
            <p role="alert" className="text-sm text-red-600">
              {formError}
            </p>
          )}

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={saving}
              className="btn-primary inline-flex items-center gap-2"
            >
              <Plus size={17} />
              {saving
                ? "Saving..."
                : editingId !== null
                  ? "Update alert"
                  : "Create alert"}
            </button>

            {editingId !== null && (
              <button
                type="button"
                onClick={resetForm}
                disabled={saving}
                className="btn-outline inline-flex items-center gap-2"
              >
                <X size={17} />
                Cancel
              </button>
            )}
          </div>
        </form>
      </section>

      {/* Saved Alerts */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold text-deep">Your alerts</h2>
            <p className="text-sm text-sage">
              Manage your saved fuel price notifications.
            </p>
          </div>

          <div className="rounded-full bg-tint px-3 py-1 text-sm font-medium text-forest">
            {alerts.length} {alerts.length === 1 ? "alert" : "alerts"}
          </div>
        </div>

        {actionError && (
          <ErrorBox message={actionError} />
        )}

        {loading ? (
          <Loading text="Loading your fuel alerts..." />
        ) : error ? (
          <ErrorBox message={error} onRetry={reload} />
        ) : alerts.length === 0 ? (
          <EmptyState
            title="No fuel alerts yet"
          >
            Create your first alert above to start tracking your preferred fuel price.
          </EmptyState>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {alerts.map((alert) => (
              <article
                key={alert.id}
                className="card space-y-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-tint text-forest">
                      <Fuel size={22} />
                    </div>

                    <div>
                      <h3 className="font-semibold capitalize text-deep">
                        {alert.fuel_type} alert
                      </h3>
                      <p className="text-sm text-sage">
                        Alert #{alert.id}
                      </p>
                    </div>
                  </div>

                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${
                      alert.is_active
                        ? "bg-green-100 text-green-700"
                        : "bg-gray-100 text-gray-600"
                    }`}
                  >
                    {alert.is_active ? "Active" : "Inactive"}
                  </span>
                </div>

                <div className="rounded-xl bg-tint p-4">
                  <p className="text-sm text-sage">Target price</p>
                  <p className="mt-1 text-2xl font-bold text-forest">
                    {formatPrice(alert.target_price)}
                    <span className="ml-1 text-sm font-normal text-sage">
                      / litre
                    </span>
                  </p>
                </div>

                <div className="space-y-2 text-sm">
                  <div className="flex items-center gap-2 text-sage">
                    <MapPin size={16} />
                    <span>Region: {alert.region || "All regions"}</span>
                  </div>

                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sage">Last notified price</span>
                    <span className="font-medium text-deep">
                      {formatPrice(alert.last_notified_price)}
                    </span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 border-t border-line pt-4">
                  <button
                    type="button"
                    onClick={() => handleToggle(alert)}
                    disabled={busyId === alert.id}
                    className="btn-outline inline-flex items-center gap-2"
                  >
                    <Power size={16} />
                    {busyId === alert.id
                      ? "Please wait..."
                      : alert.is_active
                        ? "Disable"
                        : "Enable"}
                  </button>

                  <button
                    type="button"
                    onClick={() => startEditing(alert)}
                    disabled={busyId === alert.id}
                    className="btn-outline inline-flex items-center gap-2"
                  >
                    <Pencil size={16} />
                    Edit
                  </button>

                  <button
                    type="button"
                    onClick={() => handleDelete(alert)}
                    disabled={busyId === alert.id}
                    className="btn-outline inline-flex items-center gap-2 text-red-600"
                  >
                    <Trash2 size={16} />
                    Delete
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

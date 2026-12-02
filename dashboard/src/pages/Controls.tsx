import { useEffect, useState } from "react";
import { api, ApiError } from "../api/client";
import type { CommandCategory, CommandResult, ScooterConnection, ScooterCommand } from "../api/types";
import { Card, PageHeader } from "../components/Card";
import { ErrorState, LoadingState } from "../components/States";

function ConnectionBadge({ conn }: { conn: ScooterConnection }) {
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs text-ink2">
      <span className={`h-2 w-2 rounded-full ${conn.connected ? "bg-soc-high" : "bg-soc-low"}`} />
      {conn.connected ? "Connected" : "Disconnected"}
    </span>
  );
}

function CommandButton({
  cmd,
  disabled,
  onSend,
}: {
  cmd: ScooterCommand;
  disabled: boolean;
  onSend: (id: string) => void;
}) {
  return (
    <button
      onClick={() => {
        if (cmd.confirm && !window.confirm(`Send ${cmd.name} to the scooter?`)) return;
        onSend(cmd.id);
      }}
      disabled={disabled || cmd.blocked}
      className={`rounded-lg border px-3 py-2 text-left text-sm transition-colors ${
        cmd.blocked
          ? "cursor-not-allowed border-line/50 bg-surface/50 text-ink3"
          : disabled
            ? "cursor-wait border-line bg-surface text-ink2"
            : "border-line bg-surface text-ink hover:border-ink3 hover:bg-raised active:bg-raised/80"
      }`}
      title={cmd.blocked ? `Blocked: ${cmd.name} is dangerous` : cmd.name}
    >
      <div className="flex items-center justify-between gap-2">
        <span>{cmd.name}</span>
        <span className="text-xs text-ink3">{cmd.hex}</span>
      </div>
    </button>
  );
}

export function Controls() {
  const [conn, setConn] = useState<ScooterConnection | null>(null);
  const [categories, setCategories] = useState<CommandCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const [sending, setSending] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<CommandResult | null>(null);
  const [lastError, setLastError] = useState<string | null>(null);
  const [ip, setIp] = useState(() => localStorage.getItem("olamate.scooterIp") ?? "");
  const [connecting, setConnecting] = useState(false);
  const [connectError, setConnectError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [c, catalog] = await Promise.all([
        api.scooterConnection(),
        api.scooterCommands(),
      ]);
      setConn(c);
      setCategories(catalog.commands);
      if (!ip && c.address) setIp(c.address.replace(/:\d+$/, ""));
    } catch (e) {
      setError(e instanceof Error ? e : new Error(String(e)));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const savedIp = localStorage.getItem("olamate.scooterIp");
    if (!savedIp) {
      void load();
      return;
    }

    let cancelled = false;
    setIp(savedIp);
    setConnecting(true);
    void (async () => {
      try {
        const c = await api.configureScooter(savedIp);
        if (cancelled) return;
        setConn(c);
        if (!c.connected) setConnectError(c.error ?? "Could not connect to scooter");
        const catalog = await api.scooterCommands();
        if (!cancelled) setCategories(catalog.commands);
      } catch (e) {
        if (!cancelled) setConnectError(e instanceof Error ? e.message : String(e));
      } finally {
        if (!cancelled) {
          setConnecting(false);
          setLoading(false);
        }
      }
    })();
    return () => { cancelled = true; };
  }, []);

  const handleConnect = async () => {
    setConnecting(true);
    setConnectError(null);
    try {
      localStorage.setItem("olamate.scooterIp", ip.trim());
      const c = await api.configureScooter(ip.trim());
      setConn(c);
      const catalog = await api.scooterCommands();
      setCategories(catalog.commands);
      if (!c.connected) setConnectError(c.error ?? "Could not connect to scooter");
    } catch (e) {
      setConnectError(e instanceof Error ? e.message : String(e));
    } finally {
      setConnecting(false);
    }
  };

  const handleSend = async (commandId: string) => {
    setSending(commandId);
    setLastResult(null);
    setLastError(null);
    try {
      const result = await api.sendCommand(commandId);
      setLastResult(result);
    } catch (e) {
      if (e instanceof ApiError) {
        setLastError(e.message);
      } else {
        setLastError(String(e));
      }
    } finally {
      setSending(null);
    }
  };

  if (error) return <ErrorState error={error} onRetry={load} />;
  if (loading && !conn) return <LoadingState label="Loading commands" />;

  const disconnected = !conn?.connected;

  return (
    <>
      <PageHeader
        title="Controls"
        subtitle="Commands are loaded from the connected scooter HMI profile"
        action={conn ? <ConnectionBadge conn={conn} /> : undefined}
      />

      <Card title="Scooter connection">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <label className="flex-1 text-sm text-ink2">
            Scooter IP address
            <input
              aria-label="Scooter IP address"
              value={ip}
              onChange={(event) => setIp(event.target.value)}
              onKeyDown={(event) => { if (event.key === "Enter") void handleConnect(); }}
              placeholder="e.g. 10.1.1.105"
              className="mt-1 block w-full rounded-lg border border-line bg-surface px-3 py-2 text-ink placeholder:text-ink3"
            />
          </label>
          <button
            onClick={() => void handleConnect()}
            disabled={connecting || !ip.trim()}
            className="rounded-lg border border-line bg-raised px-4 py-2 text-sm text-ink disabled:cursor-wait disabled:opacity-50"
          >{connecting ? "Connecting…" : "Connect"}</button>
        </div>
        {connectError && <p className="mt-3 text-sm text-soc-low">{connectError}</p>}
        {conn?.connected && (
          <p className="mt-3 text-sm text-ink2">
            {conn.hmi_profile_label ?? `Generation ${conn.generation ?? "unknown"}`}
            {conn.sw_version ? ` · SW ${conn.sw_version}` : ""}
          </p>
        )}
      </Card>

      {disconnected && (
        <div className="mb-4 rounded-card border border-soc-low/40 bg-surface px-5 py-4">
          <p className="text-sm font-medium text-ink">Scooter not connected</p>
          <p className="mt-1 text-sm text-ink2">Enter its IP address above. It must be reachable on this network.</p>
        </div>
      )}

      {conn?.connected && categories.length === 0 && (
        <div className="rounded-card border border-soc-low/40 bg-surface px-5 py-4 text-sm text-ink2">
          This HMI software version has no verified command profile. Controls are hidden to avoid sending commands from a different generation.
        </div>
      )}

      {(lastResult || lastError) && (
        <div className={`mb-4 rounded-card border px-5 py-3 text-sm ${
          lastError
            ? "border-soc-low/40 bg-surface text-soc-low"
            : "border-soc-high/40 bg-surface text-soc-high"
        }`}>
          {lastError
            ? lastError
            : `${lastResult!.name} sent ${lastResult!.sent}x`}
        </div>
      )}

      <div className="grid gap-4">
        {categories.map((cat) => (
          <Card key={cat.name} title={cat.name}>
            <div className="grid grid-cols-2 gap-2 md:grid-cols-3 lg:grid-cols-4">
              {cat.commands.map((cmd) => (
                <CommandButton
                  key={cmd.id}
                  cmd={cmd}
                  disabled={disconnected || sending !== null}
                  onSend={handleSend}
                />
              ))}
            </div>
          </Card>
        ))}
      </div>
    </>
  );
}

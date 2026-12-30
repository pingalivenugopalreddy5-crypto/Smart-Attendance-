import React, { useState as state, useRef, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  ScanFace,
  Video,
  UsersRound,
  BookOpen,
  History,
  Plus,
  ArrowRight,
  ShieldCheck,
  Camera,
  ChevronLeft,
  Download,
  Check,
  CircleHelp,
  Trash2,
  X,
  UserRoundPlus,
  Radio,
  ClipboardList,
} from "lucide-react";
import "./style.css";

const key = location.hash.slice(1) || sessionStorage.getItem("key") || "";
sessionStorage.setItem("key", key);
history.replaceState({}, "", location.pathname);
async function api(path: string, method = "GET", body?: any) {
  const img = body instanceof Blob;
  const r = await fetch("/api/" + path, {
    method,
    headers: {
      Authorization: "Bearer " + key,
      ...(body
        ? { "Content-Type": img ? "image/jpeg" : "application/json" }
        : {}),
    },
    body: img ? body : JSON.stringify(body),
  });
  if (!r.ok) {
    const e = await r.text();
    let m;
    try {
      m = JSON.parse(e).detail;
    } catch {}
    throw Error(typeof m === "string" ? m : e.slice(0, 180));
  }
  if (path.startsWith("export") || path === "cctv") return r;
  return r.json();
}
type S = { roll: string; name: string; cohort: string; enrolled: number };
type L = {
  id: number;
  cohort: string;
  subject: string;
  started: string;
  finished: string;
};
type M = {
  lecture: number;
  roll: string;
  status: string;
  name: string;
  method: string;
  changed: string;
  note: string;
};
type Data = {
  students: S[];
  lectures: L[];
  marks: M[];
  changes: any[];
  rtsp: boolean;
};
const statuses = ["Present", "Late", "Absent", "Excused"];
const attended = (m: M) => ["Present", "Late"].includes(m.status);
const date = (s: string) =>
  new Date(s).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
const sleep = (n: number) => new Promise((r) => setTimeout(r, n));
const grab = (node: HTMLVideoElement | HTMLCanvasElement) =>
  new Promise<Blob>((resolve, reject) => {
    const c = document.createElement("canvas"),
      v = node as HTMLVideoElement;
    c.width = v.videoWidth || node.width;
    c.height = v.videoHeight || node.height;
    c.getContext("2d")!.drawImage(node, 0, 0);
    c.toBlob(
      (b) => (b ? resolve(b) : reject(Error("No image"))),
      "image/jpeg",
      0.91,
    );
  });
function Feed({
  id,
  rtsp,
  refresh,
  student,
  close,
  onScan,
}: {
  id?: number;
  rtsp: boolean;
  refresh: () => Promise<void>;
  student?: S;
  close?: () => void;
  onScan?: (active: boolean) => void;
}) {
  const [run, setRun] = state(false),
    [source, setSource] = state("webcam"),
    [detail, setDetail] = state(false),
    [info, setInfo] = state(""),
    [error, setError] = state(""),
    [consent, setConsent] = state(false),
    [busy, setBusy] = state(false);
  const vid = useRef<HTMLVideoElement>(null),
    cc = useRef<HTMLCanvasElement>(null),
    overlay = useRef<HTMLCanvasElement>(null);
  const stamp = useRef("");
  const [limit, seconds] = state(0),
    [left, countdown] = state(0);
  useEffect(() => {
    if (!run) return;
    let stop = false,
      stream: MediaStream | undefined,
      timer: any;
    let tick: any;
    function startTimer() {
      if (limit) {
        const end = Date.now() + limit * 1000;
        countdown(limit);
        tick = setInterval(() => {
          const n = Math.ceil((end - Date.now()) / 1000);
          countdown(n);
          if (n <= 0) setRun(false);
        }, 250);
      }
    }
    const node = source === "webcam" ? vid.current! : cc.current!;
    stamp.current = "";
    const fail = (e: any) => {
      if (!stop) {
        setError(e.message);
        setRun(false);
      }
    };
    async function camera() {
      if (source === "webcam") {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        });
        if (stop) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        vid.current!.srcObject = stream;
        await vid.current!.play();
        if (stop) return;
        if (id) {
          stream.getVideoTracks()[0].onended = () =>
            fail(
              Error(
                "Webcam disconnected. Check the register before finalizing.",
              ),
            );
          await api("webcam/" + id + "/start?source=" + nonce, "POST");
          await refresh();
          if (stop) return;
          startTimer();
          await scan();
        }
      } else {
        let since = Date.now();
        while (!stop) {
          const res = await api("cctv");
          if (stop) return;
          if (
            res.status === 200 &&
            stamp.current !== res.headers.get("X-Frame")
          ) {
            const img = await createImageBitmap(await res.blob());
            if (stop) {
              img.close();
              return;
            }
            const c = cc.current!;
            c.width = img.width;
            c.height = img.height;
            c.getContext("2d")!.drawImage(img, 0, 0);
            img.close();
            stamp.current = res.headers.get("X-Frame")!;
            since = Date.now();
          }
          if (Date.now() - since > 1500) {
            stamp.current = "";
            cc.current!.getContext("2d")!.clearRect(
              0,
              0,
              cc.current!.width,
              cc.current!.height,
            );
            setInfo("Connecting to CCTV…");
          }
          if (Date.now() - since > 12000)
            throw Error("No CCTV frames. Check the RTSP connection.");
          await sleep(60);
        }
      }
    }
    async function scan() {
      let prev = "",
        seq = 0;
      while (!stop && id) {
        const version =
          source === "webcam"
            ? String(vid.current!.currentTime)
            : stamp.current;
        if (!version || version === prev || version === "0") {
          await sleep(80);
          continue;
        }
        prev = version;
        const start = performance.now(),
          jpg = await grab(node);
        if (stop) return;
        const r = await api(
          "scan/" +
            id +
            "?source=" +
            nonce +
            "&webcam=" +
            (source === "webcam") +
            "&seq=" +
            ++seq +
            "&detail=" +
            detail,
          "POST",
          jpg,
        );
        if (stop) {
          if (r.changed) await refresh();
          return;
        }
        const dt = performance.now() - start;
        const o = overlay.current!,
          ctx = o.getContext("2d")!;
        o.width = node.clientWidth;
        o.height = node.clientHeight;
        setInfo(
          r.boxes.length +
            " faces · " +
            r.ms +
            " ms AI · " +
            Math.round(dt) +
            " ms total" +
            (!r.enrolled ? " · No templates enrolled" : ""),
        );
        if (dt < 450)
          for (const item of r.boxes) {
            const [x, y, w, h] = item.box.map(
              (v: number, i: number) => v * (i % 2 ? o.height : o.width),
            );
            ctx.lineWidth = 2;
            ctx.strokeStyle = "#72efb4";
            ctx.strokeRect(x, y, w, h);
            ctx.font = "bold 12px Arial";
            ctx.fillStyle = "#103527";
            ctx.fillRect(
              x,
              Math.max(0, y - 21),
              ctx.measureText(item.label).width + 12,
              21,
            );
            ctx.fillStyle = "white";
            ctx.fillText(item.label, x + 6, Math.max(15, y - 6));
          }
        clearTimeout(timer);
        timer = setTimeout(
          () => ctx.clearRect(0, 0, o.width, o.height),
          Math.max(50, 500 - dt),
        );
        if (r.changed) await refresh();
        await sleep(Math.max(50, 260 - dt));
      }
    }
    const nonce = crypto.randomUUID();
    setInfo(student ? "One face in frame" : "Starting camera…");
    setError("");
    camera().catch(fail);
    if (source !== "webcam") {
      startTimer();
      scan().catch(fail);
    }
    if (id && source === "webcam") onScan?.(true);
    return () => {
      stop = true;
      onScan?.(false);
      clearInterval(tick);
      clearTimeout(timer);
      stream?.getTracks().forEach((t) => t.stop());
    };
  }, [run, source, detail, id]);
  async function enroll() {
    setBusy(true);
    try {
      await api(
        "enroll/" + student!.roll + "?consent=true",
        "POST",
        await grab(vid.current!),
      );
      await refresh();
      close?.();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="panel feed">
      <div className="bar">
        <b>{student ? "Face registration" : "Live view"}</b>
        {!student && (
          <>
            <select
              disabled={run}
              value={source}
              onChange={(e) => setSource(e.target.value)}
            >
              <option value="webcam">Webcam</option>
              {rtsp && <option value="rtsp">CCTV</option>}
            </select>
            <select
              disabled={run}
              value={+detail}
              onChange={(e) => setDetail(!!+e.target.value)}
            >
              <option value="0">Balanced</option>
              <option value="1">More detail</option>
            </select>
          </>
        )}
      </div>
      <div className="screen">
        {run ? (
          <>
            {source === "webcam" ? (
              <video muted playsInline ref={vid} />
            ) : (
              <canvas ref={cc} />
            )}
            <canvas className="overlay" ref={overlay} />
          </>
        ) : (
          <>
            <ScanFace size={58} strokeWidth={1.3} />
            <b>Camera off</b>
            <small>
              {student
                ? "Use a clear, front-facing view."
                : "You can also mark attendance manually."}
            </small>
          </>
        )}
      </div>
      {error && <p className="error">{error}</p>}
      <div className="bar">
        <small>
          {run ? (limit ? left + "s left · " : "") + info : "No photos saved"}
        </small>
        {!student && !run && (
          <select value={limit} onChange={(e) => seconds(+e.target.value)}>
            <option value="0">Continuous</option>
            <option value="15">15 s scan</option>
            <option value="30">30 s scan</option>
          </select>
        )}
        <button onClick={() => setRun(!run)}>
          <Video />
          {run ? "Stop camera" : "Start camera"}
        </button>
      </div>
      {student && (
        <>
          <p>
            Confirm {student.name} is present and agrees to local storage of a
            face template. Offer manual attendance if they decline.
          </p>
          <label>
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
            />{" "}
            Consent confirmed
          </label>{" "}
          <button disabled={!consent || !run || busy} onClick={enroll}>
            <Camera />
            Save template
          </button>
        </>
      )}
    </div>
  );
}
function App() {
  const [d, set] = state<Data>({
      students: [],
      lectures: [],
      marks: [],
      changes: [],
      rtsp: false,
    }),
    [tab, go] = state("Overview"),
    [modal, show] = state(""),
    [person, pick] = state<S>(),
    [selected, select] = state(0),
    [err, bad] = state(""),
    [search, query] = state(""),
    [busy, wait] = state(false);
  const [scanning, setScanning] = state(false);
  const version = useRef(0);
  async function refresh() {
    const n = ++version.current;
    const r = await api("state");
    if (version.current === n) set(r);
  }
  useEffect(() => {
    refresh().catch((e) => bad(e.message));
  }, []);
  const active = d.lectures.find((l) => !l.finished),
    session = d.lectures.find((l) => l.id === selected);
  const marks = d.marks.filter((m) => m.lecture === selected),
    pending = marks.filter((m) => !statuses.includes(m.status)).length;
  const absent = marks.filter((m) => m.status === "Absent").length;
  const unverified = marks.filter((m) => m.method === "Not seen yet").length;
  const noTemplate = marks.filter(
    (m) => !d.students.some((s) => s.roll === m.roll && s.enrolled),
  ).length;
  const done = d.lectures.filter((l) => l.finished),
    groups = [...new Set(d.students.map((s) => s.cohort))];
  async function action(task: () => Promise<void>) {
    bad("");
    wait(true);
    try {
      await task();
    } catch (e: any) {
      bad(e.message);
    } finally {
      wait(false);
    }
  }
  function nav(t: string) {
    bad("");
    query("");
    go(t);
    show("");
  }
  function open(i: number) {
    select(i);
    nav("Register");
  }
  function begin() {
    if (active) open(active.id);
    else show(groups.length ? "lecture" : "add");
  }
  function close() {
    show("");
    bad("");
  }
  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.currentTarget));
    action(async () => {
      if (modal === "add") {
        await api("students", "POST", data);
        await refresh();
        nav("Students");
      } else {
        const i = await api("lectures", "POST", data);
        await refresh();
        open(i);
      }
    });
  }
  function decide(m: M, status: string) {
    if (!status || status === m.status) return;
    const reason = session?.finished
      ? prompt("Reason for this correction")
      : "";
    if (reason === null) return;
    action(async () => {
      await api("marks/" + selected + "/" + m.roll, "PUT", { status, reason });
      await refresh();
    });
  }
  function download(fmt: string) {
    action(async () => {
      const r = await api("export/" + selected + "/" + fmt);
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await r.blob());
      a.download = "Attendance-" + selected + "." + fmt;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    });
  }
  const menu = [
    ["Overview", BookOpen],
    ["Students", UsersRound],
    ["Sessions", History],
    ["Reports", ClipboardList],
  ] as const;
  const lectures = (list: L[]) => (
    <div className="panel">
      <div className="bar">
        <b>{tab === "Overview" ? "Recent sessions" : "Class register"}</b>
        <small>{list.length} shown</small>
      </div>
      {!list.length && (
        <p>
          No sessions yet. Add your class and start a session to see it here.
        </p>
      )}
      {list.map((l) => (
        <button className="row" key={l.id} onClick={() => open(l.id)}>
          <div className="round">
            <BookOpen />
          </div>
          <div className="grow">
            {l.subject}
            <small>
              {l.cohort} · {date(l.started)}
            </small>
          </div>
          <span className={l.finished ? "Present" : "Review"}>
            {l.finished ? "Finalized" : "In progress"}
          </span>
          <ArrowRight />
        </button>
      ))}
    </div>
  );
  const filter = (
    <input
      type="search"
      placeholder="Find by name, roll or class"
      value={search}
      onChange={(e) => query(e.target.value)}
    />
  );
  const students = d.students.filter((s) =>
    [s.name, s.roll, s.cohort]
      .join(" ")
      .toLowerCase()
      .includes(search.toLowerCase()),
  );
  const title =
    tab === "Register"
      ? session?.subject
      : tab === "Overview"
        ? "Classroom overview"
        : tab;
  return (
    <>
      <aside>
        <div className="logo">
          <ScanFace size={31} /> RollCall
        </div>
        <small>FACULTY WORKSPACE</small>
        {menu.map(([name, Icon]) => (
          <button
            key={name}
            className={
              name === tab || (tab === "Register" && name === "Sessions")
                ? "chosen"
                : ""
            }
            onClick={() => nav(name)}
          >
            <Icon />
            {name}
          </button>
        ))}
        <div className="bottom">
          <ShieldCheck /> Local storage<small>Single-device pilot</small>
        </div>
      </aside>
      <main>
        <header>
          <div>
            <small>
              {tab === "Register"
                ? session?.cohort + " / " + date(session!.started)
                : new Date().toLocaleDateString("en-IN", {
                    weekday: "long",
                    day: "numeric",
                    month: "long",
                  })}
            </small>
            <h1>{title}</h1>
          </div>
          {tab === "Register" ? (
            <button className="plain" onClick={() => nav("Sessions")}>
              <ChevronLeft />
              Sessions
            </button>
          ) : tab === "Students" ? (
            <button onClick={() => show("add")}>
              <UserRoundPlus />
              Add student
            </button>
          ) : (
            <button onClick={begin}>
              {active ? <Radio /> : <Plus />}
              {active ? "Resume session" : "New session"}
            </button>
          )}
        </header>
        {!modal && err && <p className="error">{err}</p>}
        {tab === "Overview" && (
          <>
            <section className="stats">
              {[
                ["Students", d.students.length, UsersRound],
                [
                  "Face templates",
                  d.students.filter((s) => s.enrolled).length,
                  ScanFace,
                ],
                ["Finalized sessions", done.length, Check],
              ].map(([n, v, I]: any) => (
                <div className="panel" key={n}>
                  <I />
                  <small>{n}</small>
                  <strong>{v}</strong>
                </div>
              ))}
            </section>
            <div className="hero">
              <div>
                <small>CLASSROOM CAPTURE</small>
                <h2>
                  {active
                    ? "Continue " + active.subject
                    : groups.length
                      ? "Ready for your next lecture?"
                      : "Set up your first class"}
                </h2>
                <p>
                  {groups.length
                    ? "Webcam matches mark students present automatically. Check absences before finalizing."
                    : "Add students by roll number. Face registration is optional and needs consent."}
                </p>
                <button onClick={begin}>
                  {active
                    ? "Open register"
                    : groups.length
                      ? "Start attendance"
                      : "Add first student"}{" "}
                  <ArrowRight />
                </button>
              </div>
              <div className="lens">
                <ScanFace size={96} strokeWidth={1.1} />
              </div>
            </div>
            {lectures(d.lectures.slice(0, 4))}
          </>
        )}
        {tab === "Sessions" && lectures(d.lectures)}
        {tab === "Students" && (
          <div className="panel">
            <div className="bar">
              {filter}
              <small>{students.length} students</small>
            </div>
            {!students.length && (
              <p>No matching students. Use Add student to create a roster.</p>
            )}
            {students.map((s) => (
              <div className="row" key={s.roll}>
                <div className="round">{s.name[0]}</div>
                <div className="grow">
                  <b>{s.name}</b>
                  <small>
                    {s.roll} · {s.cohort}
                  </small>
                </div>
                <button
                  className="plain"
                  onClick={() => {
                    pick(s);
                    show("face");
                  }}
                >
                  <ScanFace />
                  {s.enrolled ? "Re-enroll" : "Enroll face"}
                </button>
                {s.enrolled === 1 && (
                  <button
                    className="plain"
                    onClick={() =>
                      confirm("Erase this template?") &&
                      action(async () => {
                        await api("enroll/" + s.roll, "DELETE");
                        await refresh();
                      })
                    }
                  >
                    Erase face
                  </button>
                )}
                <button
                  title="Archive student"
                  className="plain"
                  onClick={() =>
                    confirm(
                      "Archive this student and erase their face template? Past records and the roll number are retained.",
                    ) &&
                    action(async () => {
                      await api("students/" + s.roll, "DELETE");
                      await refresh();
                    })
                  }
                >
                  <Trash2 />
                </button>
              </div>
            ))}
          </div>
        )}
        {tab === "Register" && session && (
          <>
            <div className="bar">
              <b>
                {marks.filter(attended).length} attended · {absent} absent ·{" "}
                {pending > 0 ? pending + " to review · " : ""}
                {marks.length} total
              </b>
              {session.finished ? (
                <div className="exports">
                  {["csv", "xlsx", "pdf"].map((f) => (
                    <button key={f} onClick={() => download(f)}>
                      <Download />
                      {f.toUpperCase()}
                    </button>
                  ))}
                </div>
              ) : (
                <button
                  disabled={busy || pending > 0 || scanning}
                  onClick={() =>
                    action(async () => {
                      if (
                        unverified &&
                        !confirm(
                          unverified +
                            " student(s) were not recognized. Confirm you checked these absences before finalizing.",
                        )
                      )
                        return;
                      await api("finish/" + selected, "POST");
                      await refresh();
                    })
                  }
                >
                  <Check />
                  Finalize session
                </button>
              )}
            </div>
            <div className={session.finished ? "" : "columns"}>
              {!session.finished && (
                <div>
                  <Feed
                    onScan={setScanning}
                    key={selected}
                    id={selected}
                    rtsp={d.rtsp}
                    refresh={refresh}
                  />
                  <p className="hint">
                    <CircleHelp />{" "}
                    <span>
                      Webcam starts unmatched students as Absent. Verified
                      matches switch to Present. Manual edits stay in place.{" "}
                      {scanning
                        ? "Stop the camera to finalize."
                        : "Check missed faces before finalizing."}
                    </span>
                  </p>
                </div>
              )}
              <div className="panel">
                <div className="bar">
                  <b>Attendance</b>
                  <small>
                    {session.finished
                      ? "Edits require a reason"
                      : scanning
                        ? "Webcam active"
                        : "Editable"}
                  </small>
                </div>
                {!session.finished && noTemplate > 0 && (
                  <div className="notice">
                    {noTemplate} without face enrollment. Mark manually or
                    enroll in Students.
                  </div>
                )}
                {marks.map((m) => (
                  <div
                    className={
                      "row attendance-row " +
                      (m.status === "Present"
                        ? "seen"
                        : m.status === "Absent"
                          ? "missing"
                          : "")
                    }
                    key={m.roll}
                  >
                    <div className="grow">
                      <b>{m.name}</b>
                      <small>
                        {m.roll}{" "}
                        {m.method &&
                          " · " +
                            (m.method === "Not seen yet" &&
                            !d.students.some(
                              (s) => s.roll === m.roll && s.enrolled,
                            )
                              ? "No face enrolled"
                              : m.method)}
                      </small>
                    </div>
                    <select
                      aria-label={"Mark " + m.name}
                      disabled={busy}
                      className={m.status}
                      value={m.status}
                      onChange={(e) => decide(m, e.target.value)}
                    >
                      {!statuses.includes(m.status) && (
                        <option disabled>{m.status}</option>
                      )}
                      {statuses.map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
            </div>
            {session.finished && (
              <div className="panel audit">
                <b>Change history</b>
                {d.changes
                  .filter((r) => r.lecture === selected)
                  .map((r, j) => (
                    <p key={j}>
                      {r.roll} · {r.old} → {r.new}{" "}
                      {r.reason && " · " + r.reason}
                      <small>{date(r.stamp)}</small>
                    </p>
                  ))}
              </div>
            )}
          </>
        )}
        {tab === "Reports" && (
          <div className="panel">
            <div className="bar">{filter}</div>
            <p>
              Finalized sessions only. Late counts as attended. Excused sessions
              are excluded. Open a session to download its register.
            </p>
            {students.map((s) => (
              <div className="row" key={s.roll}>
                <div className="grow">
                  <b>{s.name}</b>
                  <small>
                    {s.roll} · {s.cohort}
                  </small>
                </div>
                <div>
                  {[
                    ...new Set(
                      done
                        .filter((l) => l.cohort === s.cohort)
                        .map((l) => l.subject),
                    ),
                  ].map((sub) => {
                    const records = d.marks.filter(
                      (m) =>
                        m.roll === s.roll &&
                        m.status !== "Excused" &&
                        done.some(
                          (l) => l.id === m.lecture && l.subject === sub,
                        ),
                    );
                    const n = records.filter(attended).length;
                    return (
                      <div key={sub}>
                        {sub} · {n}/{records.length}{" "}
                        <b>
                          {records.length
                            ? Math.round((100 * n) / records.length) + "%"
                            : "—"}
                        </b>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
      {modal && (
        <div className="veil">
          <div role="dialog" className="dialog">
            <div className="bar">
              <h2>
                {modal === "add"
                  ? "Add student"
                  : modal === "face"
                    ? person!.name
                    : "New session"}
              </h2>
              <button className="plain" aria-label="Close" onClick={close}>
                <X />
              </button>
            </div>
            {err && <p className="error">{err}</p>}
            {modal === "face" ? (
              <Feed
                student={person}
                rtsp={false}
                refresh={refresh}
                close={close}
              />
            ) : (
              <form onSubmit={submit}>
                {modal === "add" ? (
                  <>
                    <label>
                      Full name
                      <input name="name" required maxLength={70} />
                    </label>
                    <label>
                      Roll number
                      <input
                        name="roll"
                        required
                        pattern="[A-Za-z0-9][A-Za-z0-9_\-]{0,29}"
                        maxLength={30}
                      />
                    </label>
                    <label>
                      Class
                      <input
                        required
                        name="cohort"
                        list="groups"
                        placeholder="CSE 3A"
                        defaultValue={groups.at(-1)}
                        maxLength={40}
                      />
                    </label>
                    <datalist id="groups">
                      {groups.map((g) => (
                        <option key={g}>{g}</option>
                      ))}
                    </datalist>
                    {active && (
                      <p>New students will appear in future sessions.</p>
                    )}
                  </>
                ) : (
                  <>
                    <label>
                      Class
                      <select name="cohort">
                        {groups.map((g) => (
                          <option key={g}>{g}</option>
                        ))}
                      </select>
                    </label>
                    <label>
                      Subject
                      <input
                        name="subject"
                        placeholder="Computer Networks"
                        required
                        maxLength={80}
                      />
                    </label>
                  </>
                )}
                <button disabled={busy}>
                  {modal === "add" ? "Save student" : "Start session"}{" "}
                  <ArrowRight />
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

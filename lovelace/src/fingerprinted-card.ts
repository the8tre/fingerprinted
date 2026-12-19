import { LitElement, html, css, nothing } from "lit";
import { property, state } from "lit/decorators.js";

// ---- HA types (minimal, no @types/home-assistant-frontend dep) --------------

interface HomeAssistant {
  callService(
    domain: string,
    service: string,
    data?: Record<string, unknown>,
    target?: Record<string, unknown>,
    notifyOnError?: boolean,
    returnResponse?: boolean
  ): Promise<unknown>;
  connection: {
    subscribeEvents(
      callback: (event: HaEvent) => void,
      eventType: string
    ): Promise<() => void>;
  };
  states: Record<string, { entity_id: string; attributes: { friendly_name?: string } }>;
  language: string;
}

interface HaEvent {
  data: FingerprintedEvent;
}

interface FingerprintedEvent {
  type: string;
  user_id?: string;
  user_name?: string;
  finger?: string;
  finger_id?: number;
  scan_num?: number;
  reader_device_id?: string;
}

interface FingerInfo {
  finger: string;
  finger_id: number;
}

interface UserInfo {
  user_id: string;
  user_name: string;
  person_entity_id: string | null;
  disabled: boolean;
  fingers: FingerInfo[];
}

interface CardConfig {
  reader?: string;
}

// ---- translations -----------------------------------------------------------

type Lang = "en" | "fr" | "de";

const TRANSLATIONS: Record<Lang, Record<string, string>> = {
  en: {
    no_users: "No users configured.",
    add_user: "+ Add user",
    enroll: "+ New fingerprint",
    delete_user_label: "Delete user",
    delete_label: "Delete",
    no_fingers: "No fingerprints enrolled.",
    add_user_title: "Add user",
    link_person_hint: "Link to an existing HA person:",
    pick_person: "— pick a person —",
    name_hint: "Or add by plain name:",
    name_only_hint: "Enter a name:",
    name_placeholder: "Name",
    add: "Add",
    cancel: "Cancel",
    adding: "Adding user…",
    pick_finger: "Pick a finger for",
    enrolling: "Enrolling",
    for: "for",
    place_finger: "Place finger on reader:",
    enrolled_slot: "enrolled in slot",
    enrollment_failed_prefix: "Enrollment failed:",
    enrollment_failed_reader: "Reader reported enrollment failed.",
    close: "Close",
    delete_finger_confirm: "Delete",
    delete_finger_slot: "slot",
    delete_user_confirm: "Delete user",
    delete_user_all_fingers: "and all their enrolled fingerprints?",
  },
  fr: {
    no_users: "Aucun utilisateur configuré.",
    add_user: "+ Ajouter un utilisateur",
    enroll: "+ Nouvelle empreinte",
    delete_user_label: "Supprimer l'utilisateur",
    delete_label: "Supprimer",
    no_fingers: "Aucune empreinte enregistrée.",
    add_user_title: "Ajouter un utilisateur",
    link_person_hint: "Lier à une personne HA existante :",
    pick_person: "— choisir une personne —",
    name_hint: "Ou ajouter par nom simple :",
    name_only_hint: "Saisir un nom :",
    name_placeholder: "Nom",
    add: "Ajouter",
    cancel: "Annuler",
    adding: "Ajout en cours…",
    pick_finger: "Choisir un doigt pour",
    enrolling: "Enregistrement de",
    for: "pour",
    place_finger: "Poser le doigt sur le lecteur :",
    enrolled_slot: "enregistré dans l'emplacement",
    enrollment_failed_prefix: "Échec de l'enregistrement :",
    enrollment_failed_reader: "Le lecteur a signalé un échec d'enregistrement.",
    close: "Fermer",
    delete_finger_confirm: "Supprimer",
    delete_finger_slot: "emplacement",
    delete_user_confirm: "Supprimer l'utilisateur",
    delete_user_all_fingers: "et toutes ses empreintes enregistrées ?",
  },
  de: {
    no_users: "Keine Benutzer konfiguriert.",
    add_user: "+ Benutzer hinzufügen",
    enroll: "+ Neuer Fingerabdruck",
    delete_user_label: "Benutzer löschen",
    delete_label: "Löschen",
    no_fingers: "Keine Fingerabdrücke registriert.",
    add_user_title: "Benutzer hinzufügen",
    link_person_hint: "Mit einer vorhandenen HA-Person verknüpfen:",
    pick_person: "— Person wählen —",
    name_hint: "Oder nach Name hinzufügen:",
    name_only_hint: "Namen eingeben:",
    name_placeholder: "Name",
    add: "Hinzufügen",
    cancel: "Abbrechen",
    adding: "Benutzer wird hinzugefügt…",
    pick_finger: "Finger wählen für",
    enrolling: "Registrierung von",
    for: "für",
    place_finger: "Finger auf den Leser legen:",
    enrolled_slot: "in Slot registriert",
    enrollment_failed_prefix: "Registrierung fehlgeschlagen:",
    enrollment_failed_reader: "Der Leser hat einen Fehler gemeldet.",
    close: "Schließen",
    delete_finger_confirm: "Löschen",
    delete_finger_slot: "Slot",
    delete_user_confirm: "Benutzer löschen",
    delete_user_all_fingers: "und alle registrierten Fingerabdrücke?",
  },
};

// ---- finger display names ---------------------------------------------------

const FINGER_LABELS: Record<Lang, Record<string, string>> = {
  en: {
    left_thumb: "Left thumb", left_index: "Left index", left_middle: "Left middle",
    left_ring: "Left ring", left_little: "Left little",
    right_thumb: "Right thumb", right_index: "Right index", right_middle: "Right middle",
    right_ring: "Right ring", right_little: "Right little",
  },
  fr: {
    left_thumb: "Pouce gauche", left_index: "Index gauche", left_middle: "Majeur gauche",
    left_ring: "Annulaire gauche", left_little: "Auriculaire gauche",
    right_thumb: "Pouce droit", right_index: "Index droit", right_middle: "Majeur droit",
    right_ring: "Annulaire droit", right_little: "Auriculaire droit",
  },
  de: {
    left_thumb: "Linker Daumen", left_index: "Linker Zeigefinger", left_middle: "Linker Mittelfinger",
    left_ring: "Linker Ringfinger", left_little: "Linker kleiner Finger",
    right_thumb: "Rechter Daumen", right_index: "Rechter Zeigefinger", right_middle: "Rechter Mittelfinger",
    right_ring: "Rechter Ringfinger", right_little: "Rechter kleiner Finger",
  },
};

const ALL_FINGERS = Object.keys(FINGER_LABELS.en);
const LEFT_FINGERS = ["left_thumb", "left_index", "left_middle", "left_ring", "left_little"];
const RIGHT_FINGERS = ["right_thumb", "right_index", "right_middle", "right_ring", "right_little"];

// ---- enroll state -----------------------------------------------------------

type EnrollStep =
  | { kind: "idle" }
  | { kind: "picking"; userId: string; userName: string }
  | { kind: "scanning"; userId: string; userName: string; finger: string; scans: number; numScans: number }
  | { kind: "done"; userName: string; finger: string; slot: number }
  | { kind: "failed"; error: string };

type AddUserStep =
  | { kind: "idle" }
  | { kind: "menu" }
  | { kind: "name"; value: string }
  | { kind: "person"; personId: string }

// ---- card -------------------------------------------------------------------

class FingerprintedCard extends LitElement {
  @property({ attribute: false })
  set hass(hass: HomeAssistant) {
    const firstSet = !this._hass;
    this._hass = hass;
    if (firstSet) {
      this._loadUsers();
      this._subscribeEvents();
    }
  }
  get hass(): HomeAssistant { return this._hass!; }
  private _hass?: HomeAssistant;
  @state() private _config: CardConfig = {};
  @state() private _users: UserInfo[] = [];
  @state() private _readerName: string = "Fingerprinted";
  @state() private _entryId: string = "";
  @state() private _enroll: EnrollStep = { kind: "idle" };
  @state() private _confirmDelete: { userId: string; finger: string; slot: number } | null = null;
  @state() private _confirmDeleteUser: { userId: string; userName: string } | null = null;
  @state() private _addUser: AddUserStep = { kind: "idle" };
  @state() private _error: string | null = null;

  constructor() {
    super();
    this._users = [];
    this._readerName = "Fingerprinted";
    this._entryId = "";
    this._enroll = { kind: "idle" };
    this._confirmDelete = null;
    this._confirmDeleteUser = null;
    this._addUser = { kind: "idle" };
    this._error = null;
  }

  private _unsubEvents?: () => void;
  private _pollInterval?: ReturnType<typeof setInterval>;

  private _lang(): Lang {
    const l = this._hass?.language ?? "en";
    if (l.startsWith("fr")) return "fr";
    if (l.startsWith("de")) return "de";
    return "en";
  }

  private _t(key: string): string {
    return TRANSLATIONS[this._lang()][key] ?? TRANSLATIONS.en[key] ?? key;
  }

  private _finger(key: string): string {
    return FINGER_LABELS[this._lang()][key] ?? FINGER_LABELS.en[key] ?? key;
  }

  setConfig(config: CardConfig) {
    this._config = config;
  }

  static getConfigElement() {
    return document.createElement("fingerprinted-card-editor");
  }

  static getStubConfig() {
    return {};
  }

  connectedCallback() {
    super.connectedCallback();
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    try { this._unsubEvents?.(); } catch { /* stale sub */ }
    this._unsubEvents = undefined;
    if (this._pollInterval) { clearInterval(this._pollInterval); this._pollInterval = undefined; }
  }

  private _errMsg(e: unknown): string {
    if (e && typeof e === "object") {
      const o = e as Record<string, unknown>;
      if (typeof o.message === "string") return o.message;
      if (typeof o.error === "string") return o.error;
    }
    return String(e);
  }

  private async _pollReaderName() {
    try {
      const result = (await this._hass!.callService(
        "fingerprinted", "list_users",
        this._config.reader ? { reader: this._config.reader } : {},
        undefined, false, true
      )) as { response: { reader_name: string } };
      const name = result.response.reader_name;
      if (name && name !== this._readerName) {
        console.log("fingerprinted: reader renamed to", name);
        this._readerName = name;
      }
    } catch { /* ignore poll errors */ }
  }

  private async _loadUsers() {
    try {
      const result = (await this._hass!.callService(
        "fingerprinted",
        "list_users",
        this._config.reader ? { reader: this._config.reader } : {},
        undefined,
        false,
        true
      )) as { response: { entry_id: string; reader_name: string; users: UserInfo[] } };
      this._readerName = result.response.reader_name ?? "Fingerprinted";
      this._entryId = result.response.entry_id ?? "";
      this._users = result.response.users ?? [];
      this._error = null;
    } catch (e) {
      this._error = this._errMsg(e);
      console.error("fingerprinted list_users failed", e);
    }
  }

  private async _subscribeEvents() {
    try { this._unsubEvents?.(); } catch { /* stale sub */ }
    this._unsubEvents = undefined;
    try {
      this._unsubEvents = await this.hass.connection.subscribeEvents(
        (ev) => this._onFingerprintedEvent(ev.data),
        "fingerprinted_event"
      );
    } catch (e) {
      console.error("fingerprinted: event subscription failed", e);
    }
    if (this._pollInterval) clearInterval(this._pollInterval);
    this._pollInterval = setInterval(() => this._pollReaderName(), 10000);
  }

  private _onFingerprintedEvent(ev: FingerprintedEvent) {
    const enroll = this._enroll;
    if (enroll.kind === "scanning") {
      if (ev.type === "enrollment_scan") {
        this._enroll = { ...enroll, scans: ev.scan_num ?? enroll.scans + 1 };
      } else if (ev.type === "enrollment_done") {
        this._enroll = {
          kind: "done",
          userName: enroll.userName,
          finger: enroll.finger,
          slot: ev.finger_id!,
        };
        this._loadUsers();
      } else if (ev.type === "enrollment_failed") {
        this._enroll = { kind: "failed", error: this._t("enrollment_failed_reader") };
      }
    }
    // Reload on any delete so finger list stays current
    if (ev.type === "matched" || ev.type === "unmatched") {
      // no-op for now; card is not a real-time monitor
    }
  }

  // ---- enroll flow --------------------------------------------------------

  private _startEnroll(user: UserInfo) {
    this._enroll = { kind: "picking", userId: user.user_id, userName: user.user_name };
  }

  private async _pickFinger(finger: string) {
    const enroll = this._enroll;
    if (enroll.kind !== "picking") return;
    this._enroll = {
      kind: "scanning",
      userId: enroll.userId,
      userName: enroll.userName,
      finger,
      scans: 0,
      numScans: 2,
    };
    try {
      await this.hass.callService("fingerprinted", "enroll", {
        ...(this._config.reader ? { reader: this._config.reader } : {}),
        user: enroll.userId,
        finger,
        replace: true,
      });
    } catch (e) {
      if (this._enroll.kind === "scanning") {
        this._enroll = { kind: "failed", error: this._errMsg(e) };
      }
    }
  }

  private async _cancelEnroll() {
    try {
      await this.hass.callService("fingerprinted", "cancel_enroll", {
        ...(this._config.reader ? { reader: this._config.reader } : {}),
      });
    } catch {
      // ignore — reader may not have cancel mapped
    }
    this._enroll = { kind: "idle" };
  }

  // ---- delete flow --------------------------------------------------------

  private _askDelete(userId: string, finger: string, slot: number) {
    this._confirmDelete = { userId, finger, slot };
  }

  private async _confirmDoDelete() {
    const d = this._confirmDelete;
    if (!d) return;
    this._confirmDelete = null;
    try {
      await this.hass.callService("fingerprinted", "delete", {
        ...(this._config.reader ? { reader: this._config.reader } : {}),
        finger_id: d.slot,
      });
      await this._loadUsers();
    } catch (e) {
      this._error = this._errMsg(e);
    }
  }

  private _askDeleteUser(user: UserInfo) {
    this._confirmDeleteUser = { userId: user.user_id, userName: user.user_name };
  }

  private async _confirmDoDeleteUser() {
    const d = this._confirmDeleteUser;
    if (!d) return;
    this._confirmDeleteUser = null;
    try {
      await this.hass.callService("fingerprinted", "delete_user", {
        ...(this._config.reader ? { reader: this._config.reader } : {}),
        user: d.userId,
      });
      await this._loadUsers();
    } catch (e) {
      this._error = this._errMsg(e);
    }
  }

  // ---- render -------------------------------------------------------------

  render() {
    return html`
      <ha-card>
        <div class="card-header">
          <ha-icon icon="mdi:fingerprint"></ha-icon>
          ${this._readerName}
        </div>
        <div class="card-content">
          ${this._error ? html`<div class="error">${this._error}</div>` : nothing}
          ${this._renderEnrollOverlay()}
          ${this._renderDeleteConfirm()}
          ${this._renderDeleteUserConfirm()}
          ${this._renderAddUserOverlay()}
          ${(this._users ?? []).length === 0
            ? html`<div class="empty">${this._t("no_users")}</div>`
            : (this._users ?? []).slice().sort((a, b) => a.user_name.localeCompare(b.user_name)).map((u) => this._renderUser(u))}
          <div class="add-user-row">
            <mwc-button @click=${() => this._openAddUser()}>${this._t("add_user")}</mwc-button>
          </div>
        </div>
      </ha-card>
    `;
  }

  private _renderUser(user: UserInfo) {
    const fingerMap = new Map(user.fingers.map((f) => [f.finger, f]));
    const leftFingers = LEFT_FINGERS.map((f) => fingerMap.get(f)).filter(Boolean) as FingerInfo[];
    const rightFingers = RIGHT_FINGERS.map((f) => fingerMap.get(f)).filter(Boolean) as FingerInfo[];
    const renderFinger = (fi: FingerInfo) => html`
      <div class="finger enrolled">
        <span class="finger-label">${this._finger(fi.finger)}</span>
        <span class="slot">#${fi.finger_id}</span>
        <ha-icon-button .label=${this._t("delete_label")} ?disabled=${user.disabled} @click=${() => this._askDelete(user.user_id, fi.finger, fi.finger_id)}>
          <ha-icon icon="mdi:delete"></ha-icon>
        </ha-icon-button>
      </div>
    `;
    return html`
      <div class="user ${user.disabled ? "disabled" : ""}">
        <div class="user-header">
          <ha-icon icon=${user.person_entity_id ? "mdi:account" : "mdi:account-outline"} class="user-icon"></ha-icon>
          <span class="user-name">${user.user_name}</span>
          ${user.disabled ? nothing : html`<mwc-button dense @click=${() => this._startEnroll(user)}>${this._t("enroll")}</mwc-button>`}
          <span class="delete-btn">
            <ha-icon-button .label=${this._t("delete_user_label")} @click=${() => this._askDeleteUser(user)}>
              <ha-icon icon="mdi:delete"></ha-icon>
            </ha-icon-button>
          </span>        </div>
        <div class="fingers">
          ${user.fingers.length === 0
            ? html`<div class="no-fingers">${this._t("no_fingers")}</div>`
            : html`
              <div class="fingers-columns">
                <div class="finger-col">${leftFingers.map(renderFinger)}</div>
                <div class="finger-col">${rightFingers.map(renderFinger)}</div>
              </div>
            `}
        </div>
      </div>
    `;
  }

  private _renderEnrollOverlay() {
    const e = this._enroll;
    if (e.kind === "idle") return nothing;

    let body = nothing as unknown;

    if (e.kind === "picking") {
      const user = this._users.find((u) => u.user_id === e.userId);
      const enrolled = new Set(user?.fingers.map((f) => f.finger) ?? []);
      const renderBtn = (f: string) => html`
        <button
          class="finger-btn ${enrolled.has(f) ? "re-enroll" : ""}"
          @click=${() => this._pickFinger(f)}
        >
          ${this._finger(f)}${enrolled.has(f) ? " ✓" : ""}
        </button>
      `;
      body = html`
        <p>${this._t("pick_finger")} <strong>${e.userName}</strong>:</p>
        <div class="finger-pick-columns">
          <div class="finger-col">${LEFT_FINGERS.map(renderBtn)}</div>
          <div class="finger-col">${RIGHT_FINGERS.map(renderBtn)}</div>
        </div>
        <mwc-button @click=${() => (this._enroll = { kind: "idle" })}>${this._t("cancel")}</mwc-button>
      `;
    } else if (e.kind === "scanning") {
      const dots = Array.from({ length: e.numScans }, (_, i) =>
        i < e.scans ? "●" : "○"
      ).join(" ");
      body = html`
        <p>${this._t("enrolling")} <strong>${this._finger(e.finger)}</strong> ${this._t("for")} <strong>${e.userName}</strong></p>
        <p class="scan-progress">${this._t("place_finger")} ${dots}</p>
        <mwc-button @click=${() => this._cancelEnroll()}>${this._t("cancel")}</mwc-button>
      `;
    } else if (e.kind === "done") {
      body = html`
        <p>✓ <strong>${this._finger(e.finger)}</strong> ${this._t("enrolled_slot")} ${e.slot} ${this._t("for")} <strong>${e.userName}</strong>.</p>
        <mwc-button @click=${() => (this._enroll = { kind: "idle" })}>${this._t("close")}</mwc-button>
      `;
    } else if (e.kind === "failed") {
      body = html`
        <p class="error">${this._t("enrollment_failed_prefix")} ${e.error}</p>
        <mwc-button @click=${() => (this._enroll = { kind: "idle" })}>${this._t("close")}</mwc-button>
      `;
    }

    return html`<div class="overlay"><div class="dialog">${body}</div></div>`;
  }

  private _renderDeleteConfirm() {
    const d = this._confirmDelete;
    if (!d) return nothing;
    return html`
      <div class="overlay">
        <div class="dialog">
          <p>${this._t("delete_finger_confirm")} <strong>${this._finger(d.finger)}</strong> (${this._t("delete_finger_slot")} ${d.slot})?</p>
          <div class="dialog-actions">
            <mwc-button @click=${() => (this._confirmDelete = null)}>${this._t("cancel")}</mwc-button>
            <mwc-button raised @click=${() => this._confirmDoDelete()}>${this._t("delete_finger_confirm")}</mwc-button>
          </div>
        </div>
      </div>
    `;
  }

  private _renderDeleteUserConfirm() {
    const d = this._confirmDeleteUser;
    if (!d) return nothing;
    return html`
      <div class="overlay">
        <div class="dialog">
          <p>${this._t("delete_user_confirm")} <strong>${d.userName}</strong> ${this._t("delete_user_all_fingers")}</p>
          <div class="dialog-actions">
            <mwc-button @click=${() => (this._confirmDeleteUser = null)}>${this._t("cancel")}</mwc-button>
            <mwc-button raised @click=${() => this._confirmDoDeleteUser()}>${this._t("delete_finger_confirm")}</mwc-button>
          </div>
        </div>
      </div>
    `;
  }

  private _openAddUser() {
    this._addUser = { kind: "menu" };
  }

  private async _submitAddUser() {
    const s = this._addUser;
    if (s.kind === "name") {
      const name = s.value.trim();
      if (!name) return;
      try {
        await this._hass!.callService(
          "fingerprinted",
          "add_user",
          {
            ...(this._config.reader ? { reader: this._config.reader } : {}),
            name,
          },
          undefined,
          false,
          true
        );
        this._addUser = { kind: "idle" };
        await this._loadUsers();
      } catch (e) {
        this._error = this._errMsg(e);
        this._addUser = { kind: "idle" };
      }
    } else if (s.kind === "person") {
      if (!s.personId) return;
      try {
        await this._hass!.callService(
          "fingerprinted",
          "add_user",
          {
            ...(this._config.reader ? { reader: this._config.reader } : {}),
            person_entity_id: s.personId,
          },
          undefined,
          false,
          true
        );
        this._addUser = { kind: "idle" };
        await this._loadUsers();
      } catch (e) {
        this._error = this._errMsg(e);
        this._addUser = { kind: "idle" };
      }
    }
  }

  private _renderAddUserOverlay() {
    const s = this._addUser;
    if (s.kind === "idle") return nothing;

    if (s.kind === "menu") {
      // Get person entities not already linked
      const linkedPersons = new Set(
        this._users.map((u) => u.person_entity_id).filter(Boolean)
      );
      const persons = Object.values(this._hass?.states ?? {})
        .filter((st) => st.entity_id.startsWith("person.") && !linkedPersons.has(st.entity_id))
        .sort((a, b) =>
          (a.attributes.friendly_name ?? a.entity_id).localeCompare(
            b.attributes.friendly_name ?? b.entity_id
          )
        );
      return html`
        <div class="overlay">
          <div class="dialog">
            <p><strong>${this._t("add_user_title")}</strong></p>
            ${persons.length > 0 ? html`
              <p class="add-user-hint">${this._t("link_person_hint")}</p>
              <div class="person-row">
                <select class="person-select" id="person-select">
                  <option value="">${this._t("pick_person")}</option>
                  ${persons.map((p) => html`
                    <option value=${p.entity_id}>
                      ${p.attributes.friendly_name ?? p.entity_id}
                    </option>
                  `)}
                </select>
                <mwc-button @click=${(e: Event) => {
                  const sel = (e.target as HTMLElement)
                    .closest(".person-row")!
                    .querySelector("select") as HTMLSelectElement;
                  if (!sel.value) return;
                  this._addUser = { kind: "person", personId: sel.value };
                  this._submitAddUser();
                }}>${this._t("add")}</mwc-button>
              </div>
              <p class="add-user-hint">${this._t("name_hint")}</p>
            ` : html`<p class="add-user-hint">${this._t("name_only_hint")}</p>`}
            <div class="name-row">
              <input
                class="name-input"
                type="text"
                placeholder=${this._t("name_placeholder")}
                @keydown=${(e: KeyboardEvent) => {
                  if (e.key === "Enter") {
                    const v = (e.target as HTMLInputElement).value;
                    this._addUser = { kind: "name", value: v };
                    this._submitAddUser();
                  }
                }}
              />
              <mwc-button @click=${(e: Event) => {
                const input = (e.target as HTMLElement)
                  .closest(".name-row")!
                  .querySelector("input") as HTMLInputElement;
                this._addUser = { kind: "name", value: input.value };
                this._submitAddUser();
              }}>${this._t("add")}</mwc-button>
            </div>
            <div class="dialog-actions">
              <mwc-button @click=${() => (this._addUser = { kind: "idle" })}>${this._t("cancel")}</mwc-button>
            </div>
          </div>
        </div>
      `;
    }

    // name/person submitting states — show spinner
    return html`
      <div class="overlay">
        <div class="dialog">
          <p>${this._t("adding")}</p>
        </div>
      </div>
    `;
  }

  static styles = css`
    .add-user-row {
      display: flex;
      justify-content: flex-end;
      margin-top: 4px;
    }
    .card-header {
      font-size: var(--ha-card-header-font-size, 1.4em);
      font-weight: var(--ha-card-header-font-weight, 500);
      padding: 16px 16px 8px;
      color: var(--ha-card-header-color, var(--primary-text-color));
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .card-content {
      padding: 0 16px 16px;
      max-height: 70vh;
      overflow-y: auto;
    }
    .error {
      color: var(--error-color);
      margin-bottom: 8px;
    }
    .empty {
      color: var(--secondary-text-color);
    }
    .user {
      margin-bottom: 16px;
    }
    .user.disabled .user-icon,
    .user.disabled .user-name,
    .user.disabled .fingers {
      opacity: 0.4;
    }
    .user-header {
      display: flex;
      align-items: center;
      gap: 4px;
      justify-content: space-between;
      margin-bottom: 4px;
    }
    .user-icon {
      --mdc-icon-size: 1.2em;
      flex-shrink: 0;
    }
    .user-name {
      flex: 1;
      font-weight: bold;
      font-size: 1.05em;
    }
    .fingers {
      /* columns handled by .fingers-columns inside */
    }
    .fingers-columns,
    .finger-pick-columns {
      display: flex;
      gap: 8px;
    }
    .finger-pick-columns {
      margin: 12px 0;
    }
    .finger-col {
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .finger {
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 4px 8px;
      border-radius: 6px;
      background: var(--secondary-background-color);
      font-size: 0.85em;
      min-height: 36px;
    }
    .no-fingers {
      color: var(--secondary-text-color);
      font-size: 0.85em;
      padding: 4px 8px;
    }
    .finger.enrolled {      background: var(--success-color, #4caf50);
      color: var(--text-primary-color, #fff);
    }
    .finger-label {
      flex: 1;
    }
    .slot {
      opacity: 0.75;
      font-size: 0.8em;
    }
    .overlay {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.5);
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 999;
    }
    .dialog {
      background: var(--card-background-color);
      border-radius: 12px;
      padding: 24px;
      max-width: 360px;
      width: 90%;
    }
    .finger-btn {
      padding: 8px;
      border-radius: 6px;
      border: 1px solid var(--divider-color);
      background: var(--secondary-background-color);
      cursor: pointer;
      font-size: 0.85em;
    }
    .finger-btn.re-enroll {
      background: var(--success-color, #4caf50);
      color: var(--text-primary-color, #fff);
      border-color: var(--success-color, #4caf50);
    }
    .scan-progress {
      font-size: 1.4em;
      text-align: center;
      letter-spacing: 4px;
    }
    .dialog-actions {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
    }
    .add-user-hint {
      margin: 8px 0 4px;
      color: var(--secondary-text-color);
      font-size: 0.85em;
    }
    .person-row {
      display: flex;
      gap: 8px;
      align-items: center;
      margin-bottom: 8px;
    }
    .person-select {
      flex: 1;
      padding: 8px;
      border-radius: 6px;
      border: 1px solid var(--divider-color);
      background: var(--secondary-background-color);
      color: var(--primary-text-color);
      font-size: 0.95em;
    }
    .name-row {
      display: flex;
      gap: 8px;
      align-items: center;
      margin-top: 4px;
    }
    .name-input {
      flex: 1;
      padding: 8px;
      border-radius: 6px;
      border: 1px solid var(--divider-color);
      background: var(--secondary-background-color);
      color: var(--primary-text-color);
      font-size: 0.95em;
    }
  `;
}

customElements.define("fingerprinted-card", FingerprintedCard);

// ---- card editor ------------------------------------------------------------

class FingerprintedCardEditor extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @state() private _config: CardConfig = {};

  setConfig(config: CardConfig) {
    this._config = config;
  }

  private _valueChanged(e: CustomEvent) {
    const value = (e.target as HTMLInputElement).value;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: { ...this._config, reader: value || undefined } },
        bubbles: true,
        composed: true,
      })
    );
  }

  render() {
    const lang = (this.hass?.language ?? "en").startsWith("fr")
      ? "fr"
      : (this.hass?.language ?? "en").startsWith("de")
      ? "de"
      : "en";
    const label: Record<string, string> = {
      en: "Reader device (optional with a single reader)",
      fr: "Lecteur (facultatif s'il n'y a qu'un seul lecteur)",
      de: "Lesegerät (optional bei einem einzelnen Lesegerät)",
    };
    return html`
      <div class="editor">
        <p class="hint">${label[lang]}</p>
        <ha-device-picker
          .hass=${this.hass}
          .value=${this._config.reader ?? ""}
          .label=${label[lang]}
          .deviceFilter=${(device: { identifiers?: [string, string][]; model?: string }) =>
            (device.identifiers ?? []).some(([domain]) => domain === "fingerprinted") &&
            device.model === "Fingerprint reader"}
          @value-changed=${this._valueChanged}
        ></ha-device-picker>
      </div>
    `;
  }

  static styles = css`
    .editor { padding: 16px; }
    .hint { color: var(--secondary-text-color); font-size: 0.85em; margin: 0 0 8px; }
  `;
}

customElements.define("fingerprinted-card-editor", FingerprintedCardEditor);

// Tell HA about the card for the card picker
(window as unknown as Record<string, unknown>)["customCards"] ??= [];
((window as unknown as Record<string, unknown[]>)["customCards"]).push({
  type: "fingerprinted-card",
  name: "Fingerprinted",
  description: "Manage fingerprint users and enrollment",
});

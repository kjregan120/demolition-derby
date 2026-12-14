import { clamp } from './math';
import type { Action } from './input';

/**
 * On-screen driving controls for phones and tablets.
 *
 *   left side:  a floating steering pad (put a thumb down anywhere, slide left/right)
 *   right side: GAS, BRAKE and HANDBRAKE pedals
 *   top right:  pause; bottom centre: camera, look back, flip / back on track, horn
 *
 * Multi-touch: every pointer is tracked on its own, so you can steer, hold gas and tap the handbrake at once.
 */

/** True on devices whose main input is a finger (phones, tablets), and not on touchscreen laptops with a mouse. */
export function isTouchDevice(): boolean {
  if (typeof window === 'undefined' || !window.matchMedia) return false;
  const coarse = window.matchMedia('(pointer: coarse)').matches;
  const noHover = window.matchMedia('(hover: none)').matches;
  return navigator.maxTouchPoints > 0 && (coarse || noHover);
}

/** A phone rather than a tablet (by the short side of the screen). */
export function isPhone(): boolean {
  return isTouchDevice() && Math.min(screen.width, screen.height) < 600;
}

type Hold = 'gas' | 'brake' | 'handbrake' | 'look' | 'horn';

const STEER_RADIUS = 64; // px of thumb travel for full lock
const STEER_DEAD = 6; // px

export class TouchControls {
  readonly root: HTMLElement;
  private steerZone: HTMLElement;
  private knob: HTMLElement;
  private base: HTMLElement;
  private steerId: number | null = null;
  private steerX0 = 0;
  private steerVal = 0;
  /** which pointer holds which button */
  private holds = new Map<number, Hold>();
  private buttons = new Map<Hold, HTMLElement>();
  private resetBtn: HTMLElement;
  private _active = false;
  /** Called for one-shot buttons (pause, camera, flip). */
  onAction: (a: Action) => void = () => {};

  constructor(parent: HTMLElement) {
    const root = document.createElement('div');
    root.className = 'touch-controls';
    parent.appendChild(root);
    this.root = root;

    // ---- steering pad
    this.steerZone = this.div('tc-steer-zone', root);
    this.base = this.div('tc-steer-base', this.steerZone);
    this.knob = this.div('tc-steer-knob', this.base);
    this.div('tc-steer-hint', this.steerZone, '◀ STEER ▶');
    this.steerZone.addEventListener('pointerdown', (e) => this.steerDown(e));

    // ---- pedals
    const pedals = this.div('tc-pedals', root);
    this.holdButton('handbrake', 'tc-btn tc-hb', pedals, 'HAND<br>BRAKE');
    this.holdButton('brake', 'tc-btn tc-brake', pedals, 'BRAKE');
    this.holdButton('gas', 'tc-btn tc-gas', pedals, 'GAS');

    // ---- utility row
    const util = this.div('tc-util', root);
    this.tapButton('camera', 'tc-small', util, 'CAM');
    this.holdButton('look', 'tc-small', util, 'LOOK<br>BACK');
    this.resetBtn = this.tapButton('reset', 'tc-small', util, 'FLIP');
    this.holdButton('horn', 'tc-small', util, 'HORN');

    // ---- pause
    this.tapButton('pause', 'tc-pause', root, '❚❚');

    // pointers that leave the window or get cancelled (a notification, a system gesture) let go of everything
    const release = (e: PointerEvent) => this.release(e.pointerId);
    window.addEventListener('pointerup', release);
    window.addEventListener('pointercancel', release);
    window.addEventListener('pointermove', (e) => this.steerMove(e));
    window.addEventListener('blur', () => this.releaseAll());
    document.addEventListener('visibilitychange', () => this.releaseAll());
    // no long-press menus, text selection or double-tap zoom on the controls
    root.addEventListener('contextmenu', (e) => e.preventDefault());
    root.addEventListener('touchstart', (e) => e.preventDefault(), { passive: false });

    this.setActive(false);
  }

  private div(cls: string, parent: HTMLElement, html = '') {
    const d = document.createElement('div');
    d.className = cls;
    d.innerHTML = html;
    parent.appendChild(d);
    return d;
  }

  private holdButton(h: Hold, cls: string, parent: HTMLElement, html: string) {
    const b = this.div(cls, parent, html);
    this.buttons.set(h, b);
    b.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      try {
        b.releasePointerCapture?.(e.pointerId);
      } catch {
        /* ignore */
      }
      this.holds.set(e.pointerId, h);
      b.classList.add('down');
      navigator.vibrate?.(8);
    });
    return b;
  }

  private tapButton(a: Action, cls: string, parent: HTMLElement, html: string) {
    const b = this.div(cls, parent, html);
    b.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      b.classList.add('down');
      setTimeout(() => b.classList.remove('down'), 140);
      navigator.vibrate?.(8);
      this.onAction(a);
    });
    return b;
  }

  private steerDown(e: PointerEvent) {
    e.preventDefault();
    if (this.steerId !== null) return;
    this.steerId = e.pointerId;
    const r = this.steerZone.getBoundingClientRect();
    this.steerX0 = e.clientX;
    this.base.style.left = `${e.clientX - r.left}px`;
    this.base.style.top = `${e.clientY - r.top}px`;
    this.steerZone.classList.add('down');
    this.setKnob(0);
  }

  private steerMove(e: PointerEvent) {
    if (e.pointerId !== this.steerId) return;
    let dx = e.clientX - this.steerX0;
    // let the pad follow a thumb that slides past full lock, so coming back steers straight away
    if (Math.abs(dx) > STEER_RADIUS) {
      this.steerX0 += dx - Math.sign(dx) * STEER_RADIUS;
      const r = this.steerZone.getBoundingClientRect();
      this.base.style.left = `${this.steerX0 - r.left}px`;
      dx = Math.sign(dx) * STEER_RADIUS;
    }
    this.setKnob(dx);
  }

  private setKnob(dx: number) {
    this.knob.style.transform = `translate(calc(-50% + ${dx}px), -50%)`;
    const a = Math.max(0, Math.abs(dx) - STEER_DEAD) / (STEER_RADIUS - STEER_DEAD);
    // positive steer = left in DriverInput; a gentle curve gives fine control near the centre
    this.steerVal = -Math.sign(dx) * Math.pow(clamp(a, 0, 1), 1.3);
  }

  private release(id: number) {
    if (id === this.steerId) {
      this.steerId = null;
      this.steerZone.classList.remove('down');
      this.setKnob(0);
    }
    const h = this.holds.get(id);
    if (h) {
      this.holds.delete(id);
      if (![...this.holds.values()].includes(h)) this.buttons.get(h)?.classList.remove('down');
    }
  }

  private releaseAll() {
    for (const id of [...this.holds.keys()]) this.release(id);
    if (this.steerId !== null) this.release(this.steerId);
  }

  private held(h: Hold) {
    for (const v of this.holds.values()) if (v === h) return true;
    return false;
  }

  get active() {
    return this._active;
  }

  setActive(on: boolean) {
    this._active = on;
    document.body.classList.toggle('touch', on);
    if (!on) this.releaseAll();
  }

  /** Show the driving controls (in a match) or hide them (menus, intro, results). */
  setVisible(v: boolean) {
    const show = v && this._active;
    this.root.style.display = show ? '' : 'none';
    if (!show) this.releaseAll();
  }

  /** Label for the flip button: in a race it puts you back on the track. */
  setResetLabel(race: boolean) {
    const t = race ? 'BACK ON<br>TRACK' : 'FLIP';
    if (this.resetBtn.innerHTML !== t) this.resetBtn.innerHTML = t;
  }

  state() {
    return {
      throttle: this.held('gas') ? 1 : 0,
      brake: this.held('brake') ? 1 : 0,
      steer: this.steerVal,
      handbrake: this.held('handbrake'),
      horn: this.held('horn'),
      lookBack: this.held('look'),
    };
  }
}

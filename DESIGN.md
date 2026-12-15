---
name: EmberDesk
description: Windows tray companion for Ember mugs
colors:
  primary: '#345E72'
  primary-hover: '#254B5E'
  readout: '#354B59'
  ground: '#F1F4F6'
  paper: '#FFFFFF'
  ink: '#20313C'
  muted: '#526773'
  soft: '#E4EBEF'
  stepper: '#EDF2F5'
  preset-selected: '#DCE8EE'
  battery-track: '#5B7180'
  battery-fill: '#C1DBE7'
  line: '#D6DFE4'
  heating: '#F6D3A1'
  connected: '#216747'
  error: '#9B392A'
typography:
  reading:
    fontFamily: 'Segoe UI'
    fontSize: '34pt'
    fontWeight: 700
  heading:
    fontFamily: 'Segoe UI'
    fontSize: '19pt'
    fontWeight: 700
  title:
    fontFamily: 'Segoe UI'
    fontSize: '13pt'
    fontWeight: 700
  body:
    fontFamily: 'Segoe UI'
    fontSize: '10pt'
    fontWeight: 400
  caption:
    fontFamily: 'Segoe UI'
    fontSize: '9pt'
    fontWeight: 400
rounded:
  button: '7px'
  surface: '11px'
spacing:
  small: '6px'
  medium: '12px'
  inset: '16px'
  window: '20px'
components:
  button-primary:
    backgroundColor: '{colors.primary}'
    textColor: '{colors.paper}'
    rounded: '{rounded.button}'
    padding: '7px 10px'
  button-secondary:
    backgroundColor: '{colors.paper}'
    textColor: '{colors.ink}'
    rounded: '{rounded.button}'
  temperature-surface:
    backgroundColor: '{colors.readout}'
    textColor: '{colors.paper}'
    rounded: '{rounded.surface}'
    padding: '14px 16px'
  control-surface:
    backgroundColor: '{colors.paper}'
    textColor: '{colors.ink}'
    rounded: '{rounded.surface}'
    padding: '12px 14px'
---

# Design System: EmberDesk

## Overview

**Creative North Star: "Quiet desktop instrument"** (implementation assumption, not a confirmed brand name). The app is a small control surface next to the Windows taskbar, not a device-management dashboard. The supplied slate mug icon drives the palette. Separate daily actions from occasional setup; preserve native window chrome, keyboard access and tray behavior.

## Colors

Slate carries the live reading. The mist-grey shell separates white control areas from the readout without visual noise. Primary blue indicates actionable or selected controls; pale amber is reserved for the thermal state on the dark surface. Green accompanies an explicit connected label, never color alone. Red is used for errors.

## Typography

Segoe UI on Windows, DejaVu Sans in the Linux test environment. Current temperature is 34pt bold; the editable target is 16pt bold. Battery is 20pt bold. Battery is 20pt bold. The settings title is 19pt, application title 14pt, settings section titles 13pt. Standard labels and controls are 10pt, supporting copy 9pt and compact captions 8pt. Celsius is visually separated from the live measurement; confirmed and edited temperatures have distinct positions.

## Layout

A compact auto-sized main window, with 16px horizontal and 14px vertical outer padding. One continuous reading field with temperature, thermal state, battery and charging status, then a single target control surface and quiet footer. The window has a stable minimum width scaled with the UI font. Device management and LED color live in Mok; notification rules live in Meldingen; startup and language selection live in General / Algemeen. Settings opens as a separate native window; each tab can scroll at smaller desktop sizes. The settings window is resizable. No main-window scan or selector.

## Elevation & Depth

Flat at rest: contrast, spacing and fine lines establish hierarchy. No imitation shadows or decorative gradients. Native OS title bar and taskbar provide window identity.

## Shapes

Rounded surfaces (11px) and modest button corners (7px), generated from anti-aliased nine-slice images in memory. Thin borders on secondary controls and selected presets. No extra pictograms masquerading as controls. The original ICO is the actual tray/window icon.

## Components

- Primary and secondary buttons are real ttk controls. Hover, pressed, selected, focused and disabled states use the palette and images created by the style code. Presets indicate the confirmed value, not an unconfirmed pending command.
- The target control is a shared tinted stepper with actual focusable minus/plus buttons and a centered editable entry; it accepts comma or dot decimals. A distinct primary action is enabled only for a changed value. Presets and Off remain direct actions. Settings fields retain native spinboxes.
- Notification rules have real checkbuttons, explanatory text, editable parameters when enabled, and a native Save action. Tabs remain keyboard-selectable.
- A live reading contains current temperature, liquid state, battery percentage and charging status; disconnected values disappear. Confirmed target lives in the target header and is independent of the draft. No invented measurements.
- Native tray menu offers open, refresh, settings and quit. Native system notifications are independent of whether the window is mapped.

## Do's and Don'ts

Do keep device selection out of the everyday control panel. Do keep all test mocks out of the application runtime. Do retain real native controls and clear focus/disabled states. Don't color a status without a text label. Don't turn the supplied icon back into a dynamic temperature icon; use the tooltip instead. Don't treat a Linux UI test as proof of the Windows theme or notification transport.

The provided ICO is reproduced byte-for-byte, sourced from the user's attachment `emberdesk-round.ico`. The rendered controls were inspected in the Linux Tk test environment; native Windows styling and DPI still require on-device validation.

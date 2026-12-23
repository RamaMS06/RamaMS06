# Oren App

A member-facing finance app at Kopnuspos for savings, loans, payments and everyday account services, built in Flutter for iOS and Android.

| | |
|---|---|
| Role | Mobile Engineer |
| When | 2020 – 2024 |
| Company | Kopnuspos |
| Stack | Flutter, Dart, GetX, Riverpod, Clean Architecture, Firebase App Distribution, Payment APIs |

## The problem

Members needed savings, loans, payments and account services in one app on both iOS and Android. Financial actions have many in-between states, such as pending, rejected or expired. The app had to explain each one clearly without letting API details leak into the screens.

## What I did

- Rebuilt the app from scratch in Flutter and Dart, alongside the native Android (Kotlin) and iOS (Swift) apps.
- Structured it with Clean Architecture and SOLID: presentation, domain and data layers with repository boundaries.
- Pulled common controls, layouts, validation, loading states and service code into reusable components and packages.
- Built payment-gateway integrations behind service and repository boundaries, with explicit states for pending transactions, rejected requests, expired sessions, retries and confirmation.
- The first version used GetX. After 6 months we moved to Riverpod, feature by feature, to make smaller apps lighter and reduce coupling to a broad framework.

## How it works

A loan or payment request passes through 4 layers, and each one owns a single concern. Screens show state and accept user intent. Use cases hold the business rules without knowing about widgets or HTTP. Repositories map API responses into domain models. Releases went through a manual gate: build, smoke test against the real test environment, Firebase App Distribution, then store release.

```mermaid
flowchart LR
  PK["Shared UI packages"] --> UI["Presentation: screens and state"]
  ST["State: GetX, later Riverpod"] --> UI
  UI --> UC["Domain: use cases"]
  UC --> RP["Data: repositories"]
  RP --> API["Payment and finance APIs"]
  API -- "pending, rejected, expired or confirmed" --> RP
```

## The result

Oren was published to Google Play and the App Store from one Flutter product. Feature teams could build new finance journeys from the same shared pieces instead of duplicating screens, which reduced drift and kept interaction behavior consistent.

[← Back to profile](../../README.md)

# Hermes - Sales assistant over invoices

[Ελληνικά](README.md) · **English**

Final project for the AI for Developers programme (KEDIVIM, Athens University of Economics and Business).

**Type:** Tools / agent

The full scope document is in the [`scope/`](scope/) folder (in Greek).

## 1. Problem

The owner of a small business has all of their invoices, but simple questions such as:

- How much VAT do I have?
- Which item do I sell at a loss, and which at a high profit?
- Which item sells the most, and which the least?

require reports or a call to the accountant (and the time that takes).
As a result, the answers are not there when orders are being placed.

## 2. User

The owner or the sales manager. They type questions in natural language into a chat page that calls the API.

## 3. Data

The `samples/` folder holds two JSON files:

- `samples.json`: about 200 synthetic documents (65–75 per month) for September, October and November 2026, issued to about 10 regular customers, with 8–16 lines each. It includes sales invoices (1.1), credit notes (5.1) and cancelled documents.
- `items.json`: a catalogue of about 50 items, with their cost.

The document format is based on a real e-invoice format with Greek myDATA fields, simplified for this project. The fields are explained in `samples/README.md`.

All details (customers, VAT numbers, Marks) are fake. The Marks deliberately have a different length from real ones. The data contains no personal information, so no anonymisation is needed.

## 4. What it does

Answers natural-language questions about a time period:
number of documents by type and by transmission status to the tax authority (ΑΑΔΕ) · totals (net value, VAT per rate, gross profit, with credit notes subtracted) · best-selling items (by quantity or by revenue) · best and worst selling price per item · items with no profit or no sales at all. All through the API.

## 5. What it does NOT do

It does not issue, cancel or correct documents, because all of its tools are read-only. It makes no payments or collections and sends nothing to myDATA. It does not read PDFs, images or purchase invoices (cost comes only from `items.json`), and it gives no forecasts or tax advice.

## Repository layout

```
hermes-invoice-agent/
├── README.md            # Greek version
├── README.en.md         # this file
├── .env.example         # template for API keys, no real values
├── settings.env         # settings (model etc.), with dummy keys
├── scope/               # the scope document
├── samples/             # the data (documents and item catalogue)
└── experiments/         # prototypes, one folder per course week
```

## API keys

Real keys never go into the repository. Copy `.env.example` to `.env` in the **parent** folder of the repository and fill in the keys. The code reads `settings.env` first and then `.env`, which overrides it.
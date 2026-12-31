# Permission emails

Three emails for Harry to send. None has been sent. Fill in the parts in [brackets].

| Who | Needed for launch? | Until they say yes |
|---|---|---|
| UNODC | Yes, for city homicide rates (62 of 204 cities) | `build.py --public` uses national rates, which are openly licensed through the World Bank |
| EF | Yes, for the English slider | `build.py --public` leaves the slider out |
| Numbeo | No, optional extra | The site keeps the World Bank's country price level |

ITDP no longer needs one: its Atlas is published under the Open Database License, so credit is enough.

When a yes arrives, delete that source from `NEEDS_PERMISSION` in `pipeline/build.py`, update its licence text in `SOURCES`, and rebuild.

## 1. UNODC

To: the contact address on https://data.unodc.org (I have not confirmed one)
Subject: Permission to show city homicide rates on a free website

> Hello,
>
> I'm building City Finder, a free, non-commercial website that helps people compare world cities. It has no ads and no accounts.
>
> I'd like to show the homicide rate per 100,000 for about 60 cities from your "Victims of intentional homicide, city" table. Each figure would appear with its year, a credit to UNODC and a link to your data portal. We also turn the rates into a 0 to 1 scale to rank the cities.
>
> May I publish the figures this way? If you require particular wording for the credit, please send it to me.
>
> Thank you,
> [Name]

## 2. EF

To: the contact address on https://www.ef.com/epi/ (I have not confirmed one)
Subject: Permission to show EF EPI scores on a free website

> Hello,
>
> I'm building City Finder, a free, non-commercial website that helps people compare world cities. It has no ads and no accounts.
>
> I'd like to show EF EPI 2026 scores for about 190 cities: the city score where you publish one, otherwise the country score. Each would appear with the year, a credit to EF and a link to your report. We also turn the scores into a 0 to 1 scale to rank the cities.
>
> May I publish the scores this way? If only some of this is possible, such as country scores, please tell me.
>
> Thank you,
> [Name]

## 3. Numbeo

To: the contact address on https://www.numbeo.com (I have not confirmed one)
Subject: Showing cost of living figures on a free website

> Hello,
>
> I'm building City Finder, a free, non-commercial website that helps people compare world cities. It has no ads and no accounts.
>
> I'd like to show your cost of living and rent indexes for about 200 cities, with credit and a link on each figure. Do you allow this for non-commercial sites, and is there a licence I should apply for? I have not copied any data from your site.
>
> Thank you,
> [Name]

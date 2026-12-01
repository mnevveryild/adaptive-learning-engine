import { Routes } from '@angular/router';

import { SentenceCheck } from './check/sentence-check';
import { MistakesPage } from './mistakes/mistakes-page';
import { UnitList } from './units/unit-list';
import { UnitPage } from './units/unit-page';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'units' },
  { path: 'units', pathMatch: 'full', component: UnitList },
  { path: 'units/:id', pathMatch: 'full', redirectTo: 'units/:id/days/1' },
  { path: 'units/:id/days/:day', component: UnitPage },
  { path: 'mistakes', component: MistakesPage },
  { path: 'check', component: SentenceCheck },
  { path: '**', redirectTo: 'units' }
];

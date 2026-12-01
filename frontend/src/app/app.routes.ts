import { Routes } from '@angular/router';

import { UnitList } from './units/unit-list';
import { UnitPage } from './units/unit-page';

export const routes: Routes = [
  { path: '', component: UnitList },
  { path: 'units/:id', pathMatch: 'full', redirectTo: 'units/:id/days/1' },
  { path: 'units/:id/days/:day', component: UnitPage },
  { path: '**', redirectTo: '' }
];

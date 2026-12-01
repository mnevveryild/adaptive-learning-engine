import { Routes } from '@angular/router';

import { UnitList } from './units/unit-list';
import { UnitPage } from './units/unit-page';

export const routes: Routes = [
  { path: '', component: UnitList },
  { path: 'units/:id', component: UnitPage },
  { path: '**', redirectTo: '' }
];
